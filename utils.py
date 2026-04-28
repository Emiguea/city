import pandas as pd
import numpy as np

WATER_WEIGHTS = {
    'water_ph': 0.10,
    'water_do': 0.30,
    'water_cod': 0.30,
    'water_nh3n': 0.30
}

AIR_WEIGHTS = {
    'air_pm25': 0.35,
    'air_pm10': 0.20,
    'air_so2': 0.10,
    'air_no2': 0.15,
    'air_o3': 0.10,
    'air_co': 0.10
}

AQI_BREAKPOINTS = {
    'air_pm25': [
        (0, 35, 0, 50),
        (35, 75, 50, 100),
        (75, 115, 100, 150),
        (115, 150, 150, 200),
        (150, 250, 200, 300),
        (250, 500, 300, 500)
    ],
    'air_pm10': [
        (0, 70, 0, 50),
        (70, 150, 50, 100),
        (150, 250, 100, 150),
        (250, 350, 150, 200),
        (350, 420, 200, 300),
        (420, 600, 300, 500)
    ],
    'air_so2': [
        (0, 50, 0, 50),
        (50, 150, 50, 100),
        (150, 475, 100, 150),
        (475, 800, 150, 200),
        (800, 1600, 200, 300),
        (1600, 2620, 300, 500)
    ],
    'air_no2': [
        (0, 40, 0, 50),
        (40, 80, 50, 100),
        (80, 180, 100, 150),
        (180, 280, 150, 200),
        (280, 565, 200, 300),
        (565, 940, 300, 500)
    ],
    'air_o3': [
        (0, 160, 0, 50),
        (160, 200, 50, 100),
        (200, 300, 100, 150),
        (300, 400, 150, 200),
        (400, 800, 200, 300),
        (800, 1200, 300, 500)
    ],
    'air_co': [
        (0, 4, 0, 50),
        (4, 10, 50, 100),
        (10, 35, 100, 150),
        (35, 60, 150, 200),
        (60, 90, 200, 300),
        (90, 150, 300, 500)
    ]
}

WQI_STANDARDS = {
    'water_ph': {
        'optimal': 7.0,
        'min': 6.0,
        'max': 9.0,
        'ideal_min': 6.5,
        'ideal_max': 8.5
    },
    'water_do': {
        'excellent': 7.5,
        'good': 6.0,
        'fair': 5.0,
        'poor': 3.0,
        'max': 10.0
    },
    'water_cod': {
        'excellent': 15,
        'good': 20,
        'fair': 30,
        'poor': 40,
        'max': 100
    },
    'water_nh3n': {
        'excellent': 0.5,
        'good': 1.0,
        'fair': 1.5,
        'poor': 2.0,
        'max': 10.0
    }
}

def calculate_iaqi(concentration, breakpoints):
    if pd.isna(concentration) or concentration < 0:
        return None
    
    for bp_low, bp_high, iaqi_low, iaqi_high in breakpoints:
        if bp_low <= concentration <= bp_high:
            iaqi = ((iaqi_high - iaqi_low) / (bp_high - bp_low)) * (concentration - bp_low) + iaqi_low
            return round(iaqi, 2)
    
    if concentration > breakpoints[-1][1]:
        return 500
    
    return 0

def calculate_ph_subindex(ph):
    if pd.isna(ph):
        return None
    
    standards = WQI_STANDARDS['water_ph']
    
    if standards['ideal_min'] <= ph <= standards['ideal_max']:
        return 100
    elif standards['min'] <= ph < standards['ideal_min']:
        return 50 + (ph - standards['min']) / (standards['ideal_min'] - standards['min']) * 50
    elif standards['ideal_max'] < ph <= standards['max']:
        return 50 + (standards['max'] - ph) / (standards['max'] - standards['ideal_max']) * 50
    else:
        return 0

def calculate_do_subindex(do):
    if pd.isna(do):
        return None
    
    standards = WQI_STANDARDS['water_do']
    max_do = standards['max']
    
    do_normalized = min(do, max_do) / max_do * 100
    
    if do >= standards['excellent']:
        return min(100, do_normalized + 10)
    elif do >= standards['good']:
        return 75 + (do - standards['good']) / (standards['excellent'] - standards['good']) * 25
    elif do >= standards['fair']:
        return 50 + (do - standards['fair']) / (standards['good'] - standards['fair']) * 25
    elif do >= standards['poor']:
        return 25 + (do - standards['poor']) / (standards['fair'] - standards['poor']) * 25
    else:
        return max(0, (do / standards['poor']) * 25)

def calculate_pollutant_subindex(value, standards, is_higher_bad=True):
    if pd.isna(value):
        return None
    
    if is_higher_bad:
        if value <= standards['excellent']:
            return 100 - (value / standards['excellent']) * 20
        elif value <= standards['good']:
            return 80 - ((value - standards['excellent']) / (standards['good'] - standards['excellent'])) * 30
        elif value <= standards['fair']:
            return 50 - ((value - standards['good']) / (standards['fair'] - standards['good'])) * 25
        elif value <= standards['poor']:
            return 25 - ((value - standards['fair']) / (standards['poor'] - standards['fair'])) * 25
        else:
            return max(0, 25 - (value - standards['poor']) / standards['max'] * 25)
    else:
        if value >= standards['excellent']:
            return 100
        elif value >= standards['good']:
            return 80 + (value - standards['good']) / (standards['excellent'] - standards['good']) * 20
        elif value >= standards['fair']:
            return 50 + (value - standards['fair']) / (standards['good'] - standards['fair']) * 30
        elif value >= standards['poor']:
            return 25 + (value - standards['poor']) / (standards['fair'] - standards['poor']) * 25
        else:
            return (value / standards['poor']) * 25

def calculate_water_quality_index(row):
    subindices = {}
    weights_used = {}
    total_weight = 0
    
    if pd.notna(row.get('water_ph')):
        subindices['water_ph'] = calculate_ph_subindex(row['water_ph'])
        weights_used['water_ph'] = WATER_WEIGHTS['water_ph']
        total_weight += WATER_WEIGHTS['water_ph']
    
    if pd.notna(row.get('water_do')):
        subindices['water_do'] = calculate_do_subindex(row['water_do'])
        weights_used['water_do'] = WATER_WEIGHTS['water_do']
        total_weight += WATER_WEIGHTS['water_do']
    
    if pd.notna(row.get('water_cod')):
        subindices['water_cod'] = calculate_pollutant_subindex(
            row['water_cod'], WQI_STANDARDS['water_cod'], is_higher_bad=True
        )
        weights_used['water_cod'] = WATER_WEIGHTS['water_cod']
        total_weight += WATER_WEIGHTS['water_cod']
    
    if pd.notna(row.get('water_nh3n')):
        subindices['water_nh3n'] = calculate_pollutant_subindex(
            row['water_nh3n'], WQI_STANDARDS['water_nh3n'], is_higher_bad=True
        )
        weights_used['water_nh3n'] = WATER_WEIGHTS['water_nh3n']
        total_weight += WATER_WEIGHTS['water_nh3n']
    
    if total_weight == 0:
        return None, subindices
    
    normalized_weights = {k: v / total_weight for k, v in weights_used.items()}
    
    weighted_sum = 0
    for param, idx in subindices.items():
        if idx is not None:
            weighted_sum += idx * normalized_weights[param]
    
    wqi = round(weighted_sum, 2)
    
    min_subindex = min([v for v in subindices.values() if v is not None]) if subindices else None
    
    if min_subindex is not None and min_subindex < 40:
        wqi = wqi * 0.8 + min_subindex * 0.2
    
    return round(wqi, 2), subindices

def calculate_air_quality_index(row):
    iaqi_values = {}
    subindices = {}
    
    for param in ['air_pm25', 'air_pm10', 'air_so2', 'air_no2', 'air_o3', 'air_co']:
        value = row.get(param)
        if pd.notna(value) and param in AQI_BREAKPOINTS:
            iaqi = calculate_iaqi(value, AQI_BREAKPOINTS[param])
            if iaqi is not None:
                iaqi_values[param] = iaqi
                subindices[param] = 100 - min(100, iaqi)
    
    if not iaqi_values:
        return None, None, subindices
    
    standard_aqi = max(iaqi_values.values())
    
    weighted_sum = 0
    total_weight = 0
    for param, iaqi in iaqi_values.items():
        if param in AIR_WEIGHTS:
            subindex = 100 - min(100, iaqi)
            weighted_sum += subindex * AIR_WEIGHTS[param]
            total_weight += AIR_WEIGHTS[param]
    
    if total_weight > 0:
        weighted_score = round(weighted_sum / total_weight, 2)
    else:
        weighted_score = None
    
    primary_pollutant = max(iaqi_values, key=iaqi_values.get) if iaqi_values else None
    
    return {
        'standard_aqi': round(standard_aqi, 2),
        'weighted_score': weighted_score,
        'primary_pollutant': primary_pollutant,
        'iaqi_values': iaqi_values
    }, subindices

def calculate_environmental_score(df):
    if df.empty:
        return {'error': 'No data available'}
    
    df = df.copy()
    
    water_results = df.apply(
        lambda row: calculate_water_quality_index(row),
        axis=1,
        result_type='expand'
    )
    df['water_wqi'] = water_results[0]
    df['water_subindices'] = water_results[1]
    
    air_results = df.apply(
        lambda row: calculate_air_quality_index(row),
        axis=1,
        result_type='expand'
    )
    df['air_info'] = air_results[0]
    df['air_subindices'] = air_results[1]
    
    df['air_score'] = df['air_info'].apply(
        lambda x: x['weighted_score'] if x and x['weighted_score'] is not None else None
    )
    df['standard_aqi'] = df['air_info'].apply(
        lambda x: x['standard_aqi'] if x else None
    )
    
    df['overall_score'] = df.apply(
        lambda row: calculate_overall_score(row['water_wqi'], row['air_score']),
        axis=1
    )
    
    daily_stats = df.groupby(df['timestamp'].dt.date).agg({
        'water_wqi': lambda x: x.dropna().mean() if x.notna().any() else None,
        'air_score': lambda x: x.dropna().mean() if x.notna().any() else None,
        'standard_aqi': lambda x: x.dropna().mean() if x.notna().any() else None,
        'overall_score': lambda x: x.dropna().mean() if x.notna().any() else None
    }).reset_index()
    daily_stats.columns = ['timestamp', 'water_score', 'air_score', 'standard_aqi', 'overall_score']
    
    valid_water = df['water_wqi'].dropna()
    valid_air = df['air_score'].dropna()
    valid_overall = df['overall_score'].dropna()
    
    water_avg = valid_water.mean() if len(valid_water) > 0 else None
    air_avg = valid_air.mean() if len(valid_air) > 0 else None
    overall_avg = valid_overall.mean() if len(valid_overall) > 0 else None
    
    water_params = ['water_ph', 'water_do', 'water_cod', 'water_nh3n']
    air_params = ['air_pm25', 'air_pm10', 'air_so2', 'air_no2', 'air_o3', 'air_co']
    
    water_stats = {}
    for param in water_params:
        if param in df.columns and df[param].notna().any():
            water_stats[param] = {
                'mean': round(df[param].mean(), 2) if df[param].notna().any() else None,
                'min': round(df[param].min(), 2) if df[param].notna().any() else None,
                'max': round(df[param].max(), 2) if df[param].notna().any() else None,
                'std': round(df[param].std(), 2) if df[param].notna().any() else None,
                'subindex_mean': calculate_subindex_mean(df, param, 'water')
            }
    
    air_stats = {}
    for param in air_params:
        if param in df.columns and df[param].notna().any():
            air_stats[param] = {
                'mean': round(df[param].mean(), 2) if df[param].notna().any() else None,
                'min': round(df[param].min(), 2) if df[param].notna().any() else None,
                'max': round(df[param].max(), 2) if df[param].notna().any() else None,
                'std': round(df[param].std(), 2) if df[param].notna().any() else None,
                'iaqi_mean': calculate_iaqi_mean(df, param)
            }
    
    avg_standard_aqi = df['standard_aqi'].dropna().mean() if df['standard_aqi'].notna().any() else None
    
    trend_analysis = analyze_trend(daily_stats, 'overall_score')
    
    return {
        'overall_score': round(overall_avg, 2) if overall_avg is not None else None,
        'water_score': round(water_avg, 2) if water_avg is not None else None,
        'air_score': round(air_avg, 2) if air_avg is not None else None,
        'standard_aqi': round(avg_standard_aqi, 2) if avg_standard_aqi is not None else None,
        'water_parameters': water_stats,
        'air_parameters': air_stats,
        'water_weights': WATER_WEIGHTS,
        'air_weights': AIR_WEIGHTS,
        'daily_scores': [
            {
                'date': str(row['timestamp']),
                'water_score': round(row['water_score'], 2) if pd.notna(row['water_score']) else None,
                'air_score': round(row['air_score'], 2) if pd.notna(row['air_score']) else None,
                'standard_aqi': round(row['standard_aqi'], 2) if pd.notna(row['standard_aqi']) else None,
                'overall_score': round(row['overall_score'], 2) if pd.notna(row['overall_score']) else None
            }
            for _, row in daily_stats.iterrows()
        ],
        'trend': trend_analysis,
        'grade': get_grade(overall_avg),
        'aqi_grade': get_aqi_grade(avg_standard_aqi),
        'scoring_method': 'standard_wqi_aqi_weighted'
    }

def calculate_overall_score(water_score, air_score):
    has_water = water_score is not None and not pd.isna(water_score)
    has_air = air_score is not None and not pd.isna(air_score)
    
    if has_water and has_air:
        return (water_score * 0.5 + air_score * 0.5)
    elif has_water:
        return water_score
    elif has_air:
        return air_score
    else:
        return None

def calculate_subindex_mean(df, param, type):
    if type == 'water':
        subindices = []
        for _, row in df.iterrows():
            if param == 'water_ph' and pd.notna(row.get('water_ph')):
                idx = calculate_ph_subindex(row['water_ph'])
                if idx is not None:
                    subindices.append(idx)
            elif param == 'water_do' and pd.notna(row.get('water_do')):
                idx = calculate_do_subindex(row['water_do'])
                if idx is not None:
                    subindices.append(idx)
            elif param in ['water_cod', 'water_nh3n'] and pd.notna(row.get(param)):
                idx = calculate_pollutant_subindex(row[param], WQI_STANDARDS[param], is_higher_bad=True)
                if idx is not None:
                    subindices.append(idx)
        return round(np.mean(subindices), 2) if subindices else None
    return None

def calculate_iaqi_mean(df, param):
    if param in AQI_BREAKPOINTS:
        values = df[param].dropna()
        if len(values) > 0:
            iaqis = [calculate_iaqi(v, AQI_BREAKPOINTS[param]) for v in values]
            valid_iaqis = [i for i in iaqis if i is not None]
            return round(np.mean(valid_iaqis), 2) if valid_iaqis else None
    return None

def analyze_trend(df, column):
    if len(df) < 2:
        return {'direction': 'insufficient_data', 'change_percent': 0}
    
    df = df.sort_values('timestamp')
    first_value = df[column].iloc[0]
    last_value = df[column].iloc[-1]
    
    if pd.isna(first_value) or pd.isna(last_value) or first_value == 0:
        return {'direction': 'insufficient_data', 'change_percent': 0}
    
    change_percent = ((last_value - first_value) / first_value) * 100
    
    if change_percent > 5:
        direction = 'improving'
    elif change_percent < -5:
        direction = 'declining'
    else:
        direction = 'stable'
    
    return {
        'direction': direction,
        'change_percent': round(change_percent, 2)
    }

def get_grade(score):
    if pd.isna(score) or score is None:
        return 'N/A'
    elif score >= 90:
        return '优'
    elif score >= 80:
        return '良'
    elif score >= 70:
        return '中'
    elif score >= 60:
        return '轻度污染'
    else:
        return '重度污染'

def get_aqi_grade(aqi):
    if pd.isna(aqi) or aqi is None:
        return 'N/A'
    elif aqi <= 50:
        return '优'
    elif aqi <= 100:
        return '良'
    elif aqi <= 150:
        return '轻度污染'
    elif aqi <= 200:
        return '中度污染'
    elif aqi <= 300:
        return '重度污染'
    else:
        return '严重污染'

def calculate_governance_effectiveness(before_df, after_df, project):
    before_score = calculate_environmental_score(before_df)
    after_score = calculate_environmental_score(after_df)
    
    improvement = {}
    
    if before_score.get('overall_score') and after_score.get('overall_score'):
        score_change = after_score['overall_score'] - before_score['overall_score']
        improvement['overall_score_change'] = round(score_change, 2)
        improvement['overall_score_change_percent'] = round((score_change / before_score['overall_score']) * 100, 2) if before_score['overall_score'] > 0 else 0
    
    if before_score.get('water_score') and after_score.get('water_score'):
        score_change = after_score['water_score'] - before_score['water_score']
        improvement['water_score_change'] = round(score_change, 2)
        improvement['water_score_change_percent'] = round((score_change / before_score['water_score']) * 100, 2) if before_score['water_score'] > 0 else 0
    
    if before_score.get('air_score') and after_score.get('air_score'):
        score_change = after_score['air_score'] - before_score['air_score']
        improvement['air_score_change'] = round(score_change, 2)
        improvement['air_score_change_percent'] = round((score_change / before_score['air_score']) * 100, 2) if before_score['air_score'] > 0 else 0
    
    if before_score.get('standard_aqi') and after_score.get('standard_aqi'):
        aqi_change = before_score['standard_aqi'] - after_score['standard_aqi']
        improvement['aqi_change'] = round(aqi_change, 2)
        improvement['aqi_change_percent'] = round((aqi_change / before_score['standard_aqi']) * 100, 2) if before_score['standard_aqi'] > 0 else 0
    
    parameter_improvements = {}
    water_params = ['water_ph', 'water_do', 'water_cod', 'water_nh3n']
    air_params = ['air_pm25', 'air_pm10', 'air_so2', 'air_no2', 'air_o3', 'air_co']
    
    all_params = water_params + air_params
    
    for param in all_params:
        before_stats = before_score.get('water_parameters', {}).get(param) or before_score.get('air_parameters', {}).get(param)
        after_stats = after_score.get('water_parameters', {}).get(param) or after_score.get('air_parameters', {}).get(param)
        
        if before_stats and after_stats and before_stats.get('mean') and after_stats.get('mean'):
            before_mean = before_stats['mean']
            after_mean = after_stats['mean']
            
            if param in ['water_cod', 'water_nh3n', 'air_pm25', 'air_pm10', 'air_so2', 'air_no2', 'air_o3', 'air_co']:
                change = before_mean - after_mean
            else:
                change = after_mean - before_mean
            
            if before_mean != 0:
                change_percent = (change / before_mean) * 100
            else:
                change_percent = 0
            
            parameter_improvements[param] = {
                'before': before_mean,
                'after': after_mean,
                'change': round(change, 2),
                'change_percent': round(change_percent, 2)
            }
    
    effectiveness_score = calculate_effectiveness_score(improvement, parameter_improvements)
    
    return {
        'project_name': project.name,
        'project_location': project.location,
        'before_scores': before_score,
        'after_scores': after_score,
        'improvement': improvement,
        'parameter_improvements': parameter_improvements,
        'effectiveness_score': round(effectiveness_score, 2),
        'effectiveness_grade': get_effectiveness_grade(effectiveness_score)
    }

def calculate_effectiveness_score(improvement, parameter_improvements):
    score = 50
    
    if improvement.get('overall_score_change_percent'):
        score += improvement['overall_score_change_percent'] * 0.5
    
    if improvement.get('aqi_change_percent'):
        score += improvement['aqi_change_percent'] * 0.3
    
    param_count = len(parameter_improvements)
    if param_count > 0:
        total_improvement = sum(
            p['change_percent'] for p in parameter_improvements.values()
            if p['change_percent'] > 0
        )
        score += total_improvement * 0.2
    
    return max(0, min(100, score))

def get_effectiveness_grade(score):
    if score >= 80:
        return '显著'
    elif score >= 60:
        return '良好'
    elif score >= 40:
        return '一般'
    else:
        return '不明显'

def calculate_region_ranking(df, region_name):
    score_info = calculate_environmental_score(df)
    
    return {
        'region': region_name,
        'overall_score': score_info.get('overall_score', 0) if score_info.get('overall_score') is not None else 0,
        'water_score': score_info.get('water_score', 0) if score_info.get('water_score') is not None else 0,
        'air_score': score_info.get('air_score', 0) if score_info.get('air_score') is not None else 0,
        'standard_aqi': score_info.get('standard_aqi'),
        'grade': score_info.get('grade', 'N/A'),
        'aqi_grade': score_info.get('aqi_grade', 'N/A'),
        'trend': score_info.get('trend', {}).get('direction', 'unknown')
    }

GWP_VALUES = {
    'co2': 1,
    'ch4': 28,
    'n2o': 265
}

NATIONAL_CARBON_INTENSITY_2025 = 55.0

FOREST_CARBON_SEQUESTRATION_RATE = {
    'forest': 5.8,
    'grassland': 2.3,
    'wetland': 12.5
}

CARBON_SEQUESTRATION_PROJECT_TYPES = {
    'afforestation': {
        'name': '植树造林',
        'base_rate_per_ha': 5.8,
        'years_to_mature': 20,
        'description': '通过人工造林增加森林碳汇'
    },
    'reforestation': {
        'name': '森林恢复',
        'base_rate_per_ha': 4.5,
        'years_to_mature': 15,
        'description': '恢复退化森林的碳汇能力'
    },
    'agroforestry': {
        'name': '农林业复合',
        'base_rate_per_ha': 3.2,
        'years_to_mature': 10,
        'description': '农林复合经营增加碳汇'
    },
    'grassland_restoration': {
        'name': '草地恢复',
        'base_rate_per_ha': 2.3,
        'years_to_mature': 8,
        'description': '恢复退化草地的碳汇能力'
    },
    'wetland_restoration': {
        'name': '湿地恢复',
        'base_rate_per_ha': 12.5,
        'years_to_mature': 10,
        'description': '恢复湿地生态系统的碳汇能力'
    },
    'soil_carbon_management': {
        'name': '农田土壤碳管理',
        'base_rate_per_ha': 0.8,
        'years_to_mature': 5,
        'description': '通过保护性耕作等措施增加土壤碳汇'
    }
}

def calculate_co2_equivalent(co2_emission=0, ch4_emission=0, n2o_emission=0):
    co2e = (co2_emission or 0) * GWP_VALUES['co2'] + \
           (ch4_emission or 0) * GWP_VALUES['ch4'] + \
           (n2o_emission or 0) * GWP_VALUES['n2o']
    return round(co2e, 2)

def calculate_carbon_intensity(total_co2e, gdp_value, unit='ton_co2e_per_10k_gdp'):
    if not gdp_value or gdp_value <= 0:
        return None
    
    if unit == 'ton_co2e_per_10k_gdp':
        intensity = (total_co2e / gdp_value) * 10000
    elif unit == 'ton_co2e_per_gdp':
        intensity = total_co2e / gdp_value
    else:
        intensity = total_co2e / gdp_value
    
    return round(intensity, 2)

def calculate_carbon_sequestration(
    forest_area=0,
    grassland_area=0,
    wetland_area=0,
    project_type=None,
    project_area=0,
    years=1
):
    result = {
        'annual_sequestration': 0,
        'total_sequestration': 0,
        'breakdown': {},
        'project_details': None
    }
    
    forest_seq = (forest_area or 0) * FOREST_CARBON_SEQUESTRATION_RATE['forest']
    grassland_seq = (grassland_area or 0) * FOREST_CARBON_SEQUESTRATION_RATE['grassland']
    wetland_seq = (wetland_area or 0) * FOREST_CARBON_SEQUESTRATION_RATE['wetland']
    
    annual_total = forest_seq + grassland_seq + wetland_seq
    
    result['breakdown'] = {
        'forest': {
            'area_ha': forest_area,
            'rate_per_ha': FOREST_CARBON_SEQUESTRATION_RATE['forest'],
            'annual_sequestration': round(forest_seq, 2)
        },
        'grassland': {
            'area_ha': grassland_area,
            'rate_per_ha': FOREST_CARBON_SEQUESTRATION_RATE['grassland'],
            'annual_sequestration': round(grassland_seq, 2)
        },
        'wetland': {
            'area_ha': wetland_area,
            'rate_per_ha': FOREST_CARBON_SEQUESTRATION_RATE['wetland'],
            'annual_sequestration': round(wetland_seq, 2)
        }
    }
    
    if project_type and project_type in CARBON_SEQUESTRATION_PROJECT_TYPES:
        project_info = CARBON_SEQUESTRATION_PROJECT_TYPES[project_type]
        project_annual_seq = (project_area or 0) * project_info['base_rate_per_ha']
        
        annual_total += project_annual_seq
        
        result['project_details'] = {
            'project_type': project_type,
            'project_name': project_info['name'],
            'description': project_info['description'],
            'area_ha': project_area,
            'base_rate_per_ha': project_info['base_rate_per_ha'],
            'years_to_mature': project_info['years_to_mature'],
            'annual_sequestration': round(project_annual_seq, 2)
        }
        
        result['breakdown']['project'] = {
            'type': project_type,
            'area_ha': project_area,
            'rate_per_ha': project_info['base_rate_per_ha'],
            'annual_sequestration': round(project_annual_seq, 2)
        }
    
    result['annual_sequestration'] = round(annual_total, 2)
    result['total_sequestration'] = round(annual_total * years, 2)
    result['years'] = years
    
    result['equivalent_benefits'] = {
        'trees_equivalent': round(annual_total / 22, 0),
        'cars_off_road': round(annual_total / 4.6, 0),
        'electricity_households': round(annual_total / 0.5, 0)
    }
    
    return result

def calculate_governance_carbon_impact(
    before_emissions,
    after_emissions,
    carbon_sequestration=0,
    project_type=None
):
    result = {
        'emission_reduction': 0,
        'emission_reduction_percent': 0,
        'total_carbon_impact': 0,
        'sequestration_contribution': 0,
        'carbon_credit_potential': 0
    }
    
    before_co2e = calculate_co2_equivalent(
        co2_emission=before_emissions.get('co2', 0),
        ch4_emission=before_emissions.get('ch4', 0),
        n2o_emission=before_emissions.get('n2o', 0)
    )
    
    after_co2e = calculate_co2_equivalent(
        co2_emission=after_emissions.get('co2', 0),
        ch4_emission=after_emissions.get('ch4', 0),
        n2o_emission=after_emissions.get('n2o', 0)
    )
    
    emission_reduction = before_co2e - after_co2e
    result['emission_reduction'] = round(emission_reduction, 2)
    
    if before_co2e > 0:
        result['emission_reduction_percent'] = round((emission_reduction / before_co2e) * 100, 2)
    
    result['sequestration_contribution'] = round(carbon_sequestration, 2)
    result['total_carbon_impact'] = round(emission_reduction + carbon_sequestration, 2)
    
    result['carbon_credit_potential'] = round(result['total_carbon_impact'] * 0.7, 2)
    
    result['before_after_comparison'] = {
        'before': {
            'co2': before_emissions.get('co2', 0),
            'ch4': before_emissions.get('ch4', 0),
            'n2o': before_emissions.get('n2o', 0),
            'co2e': before_co2e
        },
        'after': {
            'co2': after_emissions.get('co2', 0),
            'ch4': after_emissions.get('ch4', 0),
            'n2o': after_emissions.get('n2o', 0),
            'co2e': after_co2e
        }
    }
    
    if project_type and project_type in CARBON_SEQUESTRATION_PROJECT_TYPES:
        result['project_info'] = CARBON_SEQUESTRATION_PROJECT_TYPES[project_type]
    
    return result

def get_weight_info():
    return {
        'water_weights': WATER_WEIGHTS,
        'air_weights': AIR_WEIGHTS,
        'water_weight_explanation': {
            'water_ph': 'pH值 - 基础指标，权重10%',
            'water_do': '溶解氧 - 关键指标，直接影响水生生物，权重30%',
            'water_cod': '化学需氧量 - 反映有机物污染程度，权重30%',
            'water_nh3n': '氨氮 - 反映营养盐污染，权重30%'
        },
        'air_weight_explanation': {
            'air_pm25': 'PM2.5 - 对人体健康影响最大，权重35%',
            'air_pm10': 'PM10 - 可吸入颗粒物，权重20%',
            'air_no2': 'NO2 - 氮氧化物，权重15%',
            'air_so2': 'SO2 - 二氧化硫，权重10%',
            'air_o3': 'O3 - 臭氧，权重10%',
            'air_co': 'CO - 一氧化碳，权重10%'
        },
        'gwp_values': GWP_VALUES,
        'carbon_sequestration_projects': CARBON_SEQUESTRATION_PROJECT_TYPES
    }
