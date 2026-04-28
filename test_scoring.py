import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils import (
    calculate_iaqi, AQI_BREAKPOINTS,
    calculate_ph_subindex, calculate_do_subindex,
    calculate_pollutant_subindex, WQI_STANDARDS,
    calculate_water_quality_index, calculate_air_quality_index,
    calculate_environmental_score, get_weight_info,
    WATER_WEIGHTS, AIR_WEIGHTS
)

def test_old_vs_new_scoring():
    print("=" * 80)
    print("评分系统重构对比测试")
    print("=" * 80)
    
    print("\n【权重体系说明】")
    weight_info = get_weight_info()
    print("\n水质指标权重:")
    for param, weight in weight_info['water_weights'].items():
        print(f"  {param}: {weight*100:.0f}% - {weight_info['water_weight_explanation'][param]}")
    
    print("\n空气质量指标权重:")
    for param, weight in weight_info['air_weights'].items():
        print(f"  {param}: {weight*100:.0f}% - {weight_info['air_weight_explanation'][param]}")
    
    print("\n" + "=" * 80)
    print("【测试场景1：优质环境数据】")
    print("=" * 80)
    
    excellent_row = {
        'water_ph': 7.2,
        'water_do': 8.5,
        'water_cod': 10,
        'water_nh3n': 0.3,
        'air_pm25': 25,
        'air_pm10': 50,
        'air_so2': 30,
        'air_no2': 30,
        'air_o3': 80,
        'air_co': 2
    }
    
    print("\n输入数据:")
    for key, value in excellent_row.items():
        print(f"  {key}: {value}")
    
    print("\n新评分方法结果:")
    wqi, water_subindices = calculate_water_quality_index(excellent_row)
    air_info, air_subindices = calculate_air_quality_index(excellent_row)
    
    print(f"  WQI水质指数: {wqi}")
    print(f"  水质各指标分指数:")
    for param, idx in water_subindices.items():
        print(f"    {param}: {idx}")
    
    print(f"\n  标准AQI: {air_info['standard_aqi']}")
    print(f"  权重空气质量评分: {air_info['weighted_score']}")
    print(f"  首要污染物: {air_info['primary_pollutant']}")
    print(f"  各污染物IAQI:")
    for param, iaqi in air_info['iaqi_values'].items():
        print(f"    {param}: {iaqi}")
    
    print("\n" + "=" * 80)
    print("【测试场景2：污染环境数据 - PM2.5严重超标】")
    print("=" * 80)
    
    polluted_row = {
        'water_ph': 7.0,
        'water_do': 7.0,
        'water_cod': 25,
        'water_nh3n': 1.2,
        'air_pm25': 180,
        'air_pm10': 200,
        'air_so2': 100,
        'air_no2': 120,
        'air_o3': 180,
        'air_co': 8
    }
    
    print("\n输入数据 (PM2.5=180 μg/m³, 严重超标):")
    for key in ['water_cod', 'water_nh3n', 'air_pm25', 'air_pm10']:
        print(f"  {key}: {polluted_row[key]}")
    
    print("\n新评分方法结果:")
    wqi, water_subindices = calculate_water_quality_index(polluted_row)
    air_info, air_subindices = calculate_air_quality_index(polluted_row)
    
    print(f"  WQI水质指数: {wqi}")
    print(f"  标准AQI: {air_info['standard_aqi']}")
    print(f"  权重空气质量评分: {air_info['weighted_score']}")
    print(f"  首要污染物: {air_info['primary_pollutant']}")
    
    print(f"\n  关键对比 - PM2.5权重最高(35%):")
    print(f"    PM2.5浓度: {polluted_row['air_pm25']} μg/m³")
    print(f"    PM2.5的IAQI: {air_info['iaqi_values']['air_pm25']}")
    print(f"    其他污染物IAQI:")
    for param in ['air_pm10', 'air_so2', 'air_no2']:
        print(f"      {param}: {air_info['iaqi_values'][param]}")
    
    print("\n" + "=" * 80)
    print("【测试场景3：综合测试 - 使用DataFrame】")
    print("=" * 80)
    
    dates = [datetime.now() - timedelta(days=i) for i in range(7, 0, -1)]
    
    test_data = pd.DataFrame({
        'timestamp': dates,
        'water_ph': [7.2, 7.1, 7.3, 7.0, 7.4, 7.2, 7.1],
        'water_do': [8.0, 7.5, 7.8, 6.5, 8.2, 7.9, 7.6],
        'water_cod': [12, 15, 18, 22, 14, 16, 13],
        'water_nh3n': [0.4, 0.5, 0.8, 1.0, 0.3, 0.6, 0.4],
        'air_pm25': [30, 45, 80, 120, 35, 55, 40],
        'air_pm10': [60, 90, 160, 220, 70, 100, 80],
        'air_so2': [25, 40, 60, 100, 30, 50, 35],
        'air_no2': [35, 50, 70, 90, 40, 60, 45],
        'air_o3': [70, 90, 120, 160, 80, 100, 85],
        'air_co': [1.5, 2.5, 4.0, 6.0, 2.0, 3.0, 2.2]
    })
    
    print(f"\n测试数据: {len(test_data)} 天的环境数据")
    print(f"\n数据概览:")
    print(test_data[['timestamp', 'water_cod', 'water_nh3n', 'air_pm25', 'air_pm10']].to_string(index=False))
    
    result = calculate_environmental_score(test_data)
    
    print(f"\n{'='*40}")
    print("综合评分结果 (新方法):")
    print(f"{'='*40}")
    print(f"  综合评分: {result['overall_score']}")
    print(f"  水质评分 (WQI): {result['water_score']}")
    print(f"  空气质量评分 (权重法): {result['air_score']}")
    print(f"  标准AQI: {result['standard_aqi']}")
    print(f"  综合等级: {result['grade']}")
    print(f"  AQI等级: {result['aqi_grade']}")
    print(f"  趋势: {result['trend']['direction']} ({result['trend']['change_percent']}%)")
    
    print(f"\n每日评分详情:")
    for daily in result['daily_scores']:
        print(f"  {daily['date']}: 综合={daily['overall_score']}, 水质={daily['water_score']}, 空气={daily['air_score']}, AQI={daily['standard_aqi']}")
    
    print("\n" + "=" * 80)
    print("【新旧方法核心差异总结】")
    print("=" * 80)
    
    print("""
旧方法问题:
1. 分数膨胀风险: 初始100分，逐项扣减，多项超标时扣分可能超过总分
2. 权重缺失: 所有指标权重相同，PM2.5和pH值影响一样
3. 方法不标准: 简单扣分制，不符合行业标准

新方法优势:
1. 标准AQI计算: 符合中国《环境空气质量标准》(GB 3095-2012)
   - IAQI分指数线性插值计算
   - 标准AQI取各污染物IAQI最大值
   - 提供权重空气质量评分作为补充

2. 科学WQI计算:
   - 各指标先转换为0-100分指数
   - 按权重加权平均 (DO、COD、NH3N各30%，pH 10%)
   - 引入"最差指标惩罚机制"：任何指标<40分，综合评分下调

3. 权重体系:
   - PM2.5权重最高(35%) - 对人体健康影响最大
   - PM10权重20%
   - NO2权重15%
   - SO2、O3、CO各10%

4. 双重评分机制:
   - 标准AQI: 符合国标，用于官方报告
   - 权重评分: 更敏感的综合指标，用于日常监测
""")

if __name__ == '__main__':
    test_old_vs_new_scoring()
