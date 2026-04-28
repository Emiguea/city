import pandas as pd
import numpy as np

def calculate_water_quality_score(row):
    score = 100
    
    if pd.notna(row.get('water_ph')):
        ph = row['water_ph']
        if 6.5 <= ph <= 8.5:
            score -= 0
        elif 6 <= ph < 6.5 or 8.5 < ph <= 9:
            score -= 10
        else:
            score -= 20
    
    if pd.notna(row.get('water_do')):
        do = row['water_do']
        if do >= 7.5:
            score -= 0
        elif 6 <= do < 7.5:
            score -= 5
        elif 5 <= do < 6:
            score -= 10
        elif 3 <= do < 5:
            score -= 15
        else:
            score -= 25
    
    if pd.notna(row.get('water_cod')):
        cod = row['water_cod']
        if cod <= 15:
            score -= 0
        elif 15 < cod <= 20:
            score -= 5
        elif 20 < cod <= 30:
            score -= 10
        elif 30 < cod <= 40:
            score -= 15
        else:
            score -= 25
    
    if pd.notna(row.get('water_nh3n')):
        nh3n = row['water_nh3n']
        if nh3n <= 0.5:
            score -= 0
        elif 0.5 < nh3n <= 1.0:
            score -= 5
        elif 1.0 < nh3n <= 1.5:
            score -= 10
        elif 1.5 < nh3n <= 2.0:
            score -= 15
        else:
            score -= 25
    
    return max(0, score)

def calculate_air_quality_score(row):
    score = 100
    
    if pd.notna(row.get('air_pm25')):
        pm25 = row['air_pm25']
        if pm25 <= 35:
            score -= 0
        elif 35 < pm25 <= 75:
            score -= 5
        elif 75 < pm25 <= 115:
            score -= 10
        elif 115 < pm25 <= 150:
            score -= 15
        else:
            score -= 25
    
    if pd.notna(row.get('air_pm10')):
        pm10 = row['air_pm10']
        if pm10 <= 70:
            score -= 0
        elif 70 < pm10 <= 150:
            score -= 5
        elif 150 < pm10 <= 250:
            score -= 10
        elif 250 < pm10 <= 350:
            score -= 15
        else:
            score -= 25
    
    if pd.notna(row.get('air_so2')):
        so2 = row['air_so2']
        if so2 <= 50:
            score -= 0
        elif 50 < so2 <= 150:
            score -= 5
        elif 150 < so2 <= 475:
            score -= 10
        else:
            score -= 15
    
    if pd.notna(row.get('air_no2')):
        no2 = row['air_no2']
        if no2 <= 40:
            score -= 0
        elif 40 < no2 <= 80:
            score -= 5
        elif 80 < no2 <= 180:
            score -= 10
        else:
            score -= 15
    
    if pd.notna(row.get('air_o3')):
        o3 = row['air_o3']
        if o3 <= 160:
            score -= 0
        elif 160 < o3 <= 200:
            score -= 5
        elif 200 < o3 <= 300:
            score -= 10
        else:
            score -= 15
    
    if pd.notna(row.get('air_co')):
        co = row['air_co']
        if co <= 4:
            score -= 0
        elif 4 < co <= 10:
            score -= 5
        elif 10 < co <= 35:
            score -= 10
        else:
            score -= 15
    
    return max(0, score)

def calculate_environmental_score(df):
    if df.empty:
        return {'error': 'No data available'}
    
    df = df.copy()
    
    df['water_score'] = df.apply(calculate_water_quality_score, axis=1)
    df['air_score'] = df.apply(calculate_air_quality_score, axis=1)
    
    df['overall_score'] = df.apply(
        lambda row: (row['water_score'] + row['air_score']) / 2 
        if pd.notna(row['water_score']) and pd.notna(row['air_score'])
        else row['water_score'] if pd.notna(row['water_score'])
        else row['air_score'],
        axis=1
    )
    
    daily_stats = df.groupby(df['timestamp'].dt.date).agg({
        'water_score': 'mean',
        'air_score': 'mean',
        'overall_score': 'mean'
    }).reset_index()
    
    overall_avg = df[['water_score', 'air_score', 'overall_score']].mean()
    
    water_params = ['water_ph', 'water_do', 'water_cod', 'water_nh3n']
    air_params = ['air_pm25', 'air_pm10', 'air_so2', 'air_no2', 'air_o3', 'air_co']
    
    water_stats = {}
    for param in water_params:
        if param in df.columns and df[param].notna().any():
            water_stats[param] = {
                'mean': round(df[param].mean(), 2) if df[param].notna().any() else None,
                'min': round(df[param].min(), 2) if df[param].notna().any() else None,
                'max': round(df[param].max(), 2) if df[param].notna().any() else None,
                'std': round(df[param].std(), 2) if df[param].notna().any() else None
            }
    
    air_stats = {}
    for param in air_params:
        if param in df.columns and df[param].notna().any():
            air_stats[param] = {
                'mean': round(df[param].mean(), 2) if df[param].notna().any() else None,
                'min': round(df[param].min(), 2) if df[param].notna().any() else None,
                'max': round(df[param].max(), 2) if df[param].notna().any() else None,
                'std': round(df[param].std(), 2) if df[param].notna().any() else None
            }
    
    trend_analysis = analyze_trend(daily_stats, 'overall_score')
    
    return {
        'overall_score': round(overall_avg['overall_score'], 2) if pd.notna(overall_avg['overall_score']) else None,
        'water_score': round(overall_avg['water_score'], 2) if pd.notna(overall_avg['water_score']) else None,
        'air_score': round(overall_avg['air_score'], 2) if pd.notna(overall_avg['air_score']) else None,
        'water_parameters': water_stats,
        'air_parameters': air_stats,
        'daily_scores': [
            {
                'date': str(row['timestamp']),
                'water_score': round(row['water_score'], 2) if pd.notna(row['water_score']) else None,
                'air_score': round(row['air_score'], 2) if pd.notna(row['air_score']) else None,
                'overall_score': round(row['overall_score'], 2) if pd.notna(row['overall_score']) else None
            }
            for _, row in daily_stats.iterrows()
        ],
        'trend': trend_analysis,
        'grade': get_grade(overall_avg['overall_score'])
    }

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
    if pd.isna(score):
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
    
    parameter_improvements = {}
    water_params = ['water_ph', 'water_do', 'water_cod', 'water_nh3n']
    air_params = ['air_pm25', 'air_pm10', 'air_so2', 'air_no2', 'air_o3', 'air_co']
    
    all_params = water_params + air_params
    
    for param in all_params:
        if param in before_score.get('water_parameters', {}) or param in before_score.get('air_parameters', {}):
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
    
    param_count = len(parameter_improvements)
    if param_count > 0:
        total_improvement = sum(
            p['change_percent'] for p in parameter_improvements.values()
            if p['change_percent'] > 0
        )
        score += total_improvement * 0.3
    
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
        'overall_score': score_info.get('overall_score', 0),
        'water_score': score_info.get('water_score', 0),
        'air_score': score_info.get('air_score', 0),
        'grade': score_info.get('grade', 'N/A'),
        'trend': score_info.get('trend', {}).get('direction', 'unknown')
    }
