from flask import Flask, render_template, jsonify, request
from config import Config
from extensions import db
from validators import (
    Validator, create_error_response,
    STATION_SCHEMA, ENVIRONMENTAL_DATA_SCHEMA,
    GOVERNANCE_PROJECT_SCHEMA, CARBON_MONITORING_SCHEMA,
    CARBON_FLOW_SCHEMA, REGIONAL_CARBON_STATS_SCHEMA,
    CARBON_SEQUESTRATION_CALC_SCHEMA, QUERY_PARAM_SCHEMAS,
    validate_integer, validate_date
)
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Optional, Tuple

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

from models import (
    MonitoringStation, EnvironmentalData, GovernanceProject, Alert,
    CarbonMonitoringData, CarbonFlowData, RegionalCarbonStats
)

def validate_query_params(params, schema_names=None) -> Tuple[dict, Optional[dict]]:
    if schema_names is None:
        schema_names = ['station_id', 'start_date', 'end_date', 'year', 'region', 'days']
    
    validator = Validator()
    result = {}
    
    for name in schema_names:
        if name in QUERY_PARAM_SCHEMAS:
            value = params.get(name)
            result[name] = validator.validate(value, name, QUERY_PARAM_SCHEMAS[name])
    
    if validator.has_errors():
        return result, create_error_response(validator.errors)[0]
    
    return result, None

def validate_json_body(schema) -> Tuple[dict, Optional[dict]]:
    try:
        data = request.get_json()
        if data is None:
            return {}, create_error_response([{
                'field': 'request',
                'message': '请求体必须是有效的JSON格式',
                'value': None
            }])[0]
    except Exception as e:
        return {}, create_error_response([{
            'field': 'request',
            'message': f'JSON解析失败: {str(e)}',
            'value': None
        }])[0]
    
    validator = Validator()
    validated_data = validator.validate_dict(data, schema)
    
    if validator.has_errors():
        return validated_data, create_error_response(validator.errors)[0]
    
    return validated_data, None

@app.errorhandler(400)
def bad_request_error(error):
    return jsonify({
        'success': False,
        'error': 'Bad Request',
        'message': str(error),
        'timestamp': datetime.utcnow().isoformat()
    }), 400

@app.errorhandler(404)
def not_found_error(error):
    return jsonify({
        'success': False,
        'error': 'Not Found',
        'message': '请求的资源不存在',
        'timestamp': datetime.utcnow().isoformat()
    }), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        'success': False,
        'error': 'Internal Server Error',
        'message': '服务器内部错误，请稍后重试',
        'timestamp': datetime.utcnow().isoformat()
    }), 500

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

@app.route('/stations')
def stations():
    return render_template('stations.html')

@app.route('/data-entry')
def data_entry():
    return render_template('data_entry.html')

@app.route('/governance')
def governance():
    return render_template('governance.html')

@app.route('/alerts')
def alerts():
    return render_template('alerts.html')

@app.route('/carbon-dashboard')
def carbon_dashboard():
    return render_template('carbon_dashboard.html')

@app.route('/api/stations', methods=['GET', 'POST'])
def api_stations():
    if request.method == 'GET':
        stations = MonitoringStation.query.all()
        return jsonify([{
            'id': s.id,
            'name': s.name,
            'location': s.location,
            'type': s.type,
            'status': s.status
        } for s in stations])
    
    elif request.method == 'POST':
        validated_data, error = validate_json_body(STATION_SCHEMA)
        if error:
            return jsonify(error), 400
        
        station = MonitoringStation(
            name=validated_data['name'],
            location=validated_data.get('location'),
            type=validated_data.get('type'),
            status=validated_data.get('status', 'active')
        )
        db.session.add(station)
        db.session.commit()
        return jsonify({'success': True, 'id': station.id}), 201

@app.route('/api/environmental-data', methods=['GET', 'POST'])
def api_environmental_data():
    if request.method == 'GET':
        params, error = validate_query_params(request.args, ['station_id', 'start_date', 'end_date'])
        if error:
            return jsonify(error), 400
        
        query = EnvironmentalData.query
        
        station_id = params.get('station_id')
        start_date = params.get('start_date')
        end_date = params.get('end_date')
        
        if station_id is not None:
            query = query.filter_by(station_id=station_id)
        if start_date:
            query = query.filter(EnvironmentalData.timestamp >= start_date)
        if end_date:
            query = query.filter(EnvironmentalData.timestamp <= end_date + timedelta(days=1))
        
        data = query.order_by(EnvironmentalData.timestamp.desc()).all()
        
        return jsonify([{
            'id': d.id,
            'station_id': d.station_id,
            'station_name': d.station.name if d.station else None,
            'timestamp': d.timestamp.isoformat(),
            'water_ph': d.water_ph,
            'water_do': d.water_do,
            'water_cod': d.water_cod,
            'water_nh3n': d.water_nh3n,
            'air_pm25': d.air_pm25,
            'air_pm10': d.air_pm10,
            'air_so2': d.air_so2,
            'air_no2': d.air_no2,
            'air_o3': d.air_o3,
            'air_co': d.air_co
        } for d in data])
    
    elif request.method == 'POST':
        validated_data, error = validate_json_body(ENVIRONMENTAL_DATA_SCHEMA)
        if error:
            return jsonify(error), 400
        
        station = MonitoringStation.query.get(validated_data['station_id'])
        if not station:
            return jsonify({
                'success': False,
                'error': 'Station not found',
                'errors': [{'field': 'station_id', 'message': '监测站点不存在', 'value': validated_data['station_id']}]
            }), 404
        
        timestamp = validated_data.get('timestamp') or datetime.now()
        
        env_data = EnvironmentalData(
            station_id=validated_data['station_id'],
            timestamp=timestamp,
            water_ph=validated_data.get('water_ph'),
            water_do=validated_data.get('water_do'),
            water_cod=validated_data.get('water_cod'),
            water_nh3n=validated_data.get('water_nh3n'),
            air_pm25=validated_data.get('air_pm25'),
            air_pm10=validated_data.get('air_pm10'),
            air_so2=validated_data.get('air_so2'),
            air_no2=validated_data.get('air_no2'),
            air_o3=validated_data.get('air_o3'),
            air_co=validated_data.get('air_co')
        )
        db.session.add(env_data)
        db.session.commit()
        
        check_alerts(env_data)
        
        return jsonify({'success': True, 'id': env_data.id}), 201

@app.route('/api/governance-projects', methods=['GET', 'POST'])
def api_governance_projects():
    if request.method == 'GET':
        projects = GovernanceProject.query.all()
        return jsonify([{
            'id': p.id,
            'name': p.name,
            'description': p.description,
            'location': p.location,
            'start_date': p.start_date.isoformat() if p.start_date else None,
            'end_date': p.end_date.isoformat() if p.end_date else None,
            'status': p.status,
            'budget': p.budget,
            'expected_improvement': p.expected_improvement,
            'project_type': p.project_type,
            'carbon_reduction_target': p.carbon_reduction_target,
            'actual_carbon_reduction': p.actual_carbon_reduction,
            'carbon_sequestration': p.carbon_sequestration
        } for p in projects])
    
    elif request.method == 'POST':
        validated_data, error = validate_json_body(GOVERNANCE_PROJECT_SCHEMA)
        if error:
            return jsonify(error), 400
        
        project = GovernanceProject(
            name=validated_data['name'],
            description=validated_data.get('description'),
            location=validated_data.get('location'),
            start_date=validated_data.get('start_date'),
            end_date=validated_data.get('end_date'),
            status=validated_data.get('status', 'planning'),
            budget=validated_data.get('budget'),
            expected_improvement=validated_data.get('expected_improvement'),
            project_type=validated_data.get('project_type'),
            carbon_reduction_target=validated_data.get('carbon_reduction_target'),
            actual_carbon_reduction=validated_data.get('actual_carbon_reduction'),
            carbon_sequestration=validated_data.get('carbon_sequestration')
        )
        db.session.add(project)
        db.session.commit()
        return jsonify({'success': True, 'id': project.id}), 201

@app.route('/api/alerts', methods=['GET'])
def api_alerts():
    alerts = Alert.query.order_by(Alert.created_at.desc()).all()
    return jsonify([{
        'id': a.id,
        'station_id': a.station_id,
        'station_name': a.station.name if a.station else None,
        'type': a.type,
        'message': a.message,
        'level': a.level,
        'created_at': a.created_at.isoformat(),
        'resolved': a.resolved,
        'resolved_at': a.resolved_at.isoformat() if a.resolved_at else None
    } for a in alerts])

@app.route('/api/alerts/<int:alert_id>/resolve', methods=['PUT'])
def resolve_alert(alert_id):
    alert = Alert.query.get(alert_id)
    if not alert:
        return jsonify({'error': 'Alert not found'}), 404
    
    alert.resolved = True
    alert.resolved_at = datetime.utcnow()
    db.session.commit()
    
    return jsonify({'success': True})

@app.route('/api/environmental-score', methods=['GET'])
def api_environmental_score():
    from utils import calculate_environmental_score
    
    params, error = validate_query_params(request.args, ['station_id', 'start_date', 'end_date'])
    if error:
        return jsonify(error), 400
    
    station_id = params.get('station_id')
    start_date = params.get('start_date')
    end_date = params.get('end_date')
    
    query = EnvironmentalData.query
    
    if station_id is not None:
        query = query.filter_by(station_id=station_id)
    if start_date:
        query = query.filter(EnvironmentalData.timestamp >= start_date)
    if end_date:
        query = query.filter(EnvironmentalData.timestamp <= end_date + timedelta(days=1))
    
    data = query.order_by(EnvironmentalData.timestamp).all()
    
    if not data:
        return jsonify({'error': 'No data found'}), 404
    
    df = pd.DataFrame([{
        'timestamp': d.timestamp,
        'station_id': d.station_id,
        'water_ph': d.water_ph,
        'water_do': d.water_do,
        'water_cod': d.water_cod,
        'water_nh3n': d.water_nh3n,
        'air_pm25': d.air_pm25,
        'air_pm10': d.air_pm10,
        'air_so2': d.air_so2,
        'air_no2': d.air_no2,
        'air_o3': d.air_o3,
        'air_co': d.air_co
    } for d in data])
    
    scores = calculate_environmental_score(df)
    
    return jsonify(scores)

@app.route('/api/governance-effectiveness', methods=['GET'])
def api_governance_effectiveness():
    from utils import calculate_governance_effectiveness
    
    project_id = request.args.get('project_id')
    
    if not project_id:
        return jsonify({'error': 'Project ID is required'}), 400
    
    project = GovernanceProject.query.get(project_id)
    if not project:
        return jsonify({'error': 'Project not found'}), 404
    
    before_data = EnvironmentalData.query.filter(
        EnvironmentalData.timestamp < project.start_date
    ).order_by(EnvironmentalData.timestamp).all()
    
    after_data = EnvironmentalData.query.filter(
        EnvironmentalData.timestamp > project.start_date
    ).order_by(EnvironmentalData.timestamp).all()
    
    if not before_data or not after_data:
        return jsonify({'error': 'Insufficient data for comparison'}), 400
    
    before_df = pd.DataFrame([{
        'timestamp': d.timestamp,
        'water_ph': d.water_ph,
        'water_do': d.water_do,
        'water_cod': d.water_cod,
        'water_nh3n': d.water_nh3n,
        'air_pm25': d.air_pm25,
        'air_pm10': d.air_pm10,
        'air_so2': d.air_so2,
        'air_no2': d.air_no2,
        'air_o3': d.air_o3,
        'air_co': d.air_co
    } for d in before_data])
    
    after_df = pd.DataFrame([{
        'timestamp': d.timestamp,
        'water_ph': d.water_ph,
        'water_do': d.water_do,
        'water_cod': d.water_cod,
        'water_nh3n': d.water_nh3n,
        'air_pm25': d.air_pm25,
        'air_pm10': d.air_pm10,
        'air_so2': d.air_so2,
        'air_no2': d.air_no2,
        'air_o3': d.air_o3,
        'air_co': d.air_co
    } for d in after_data])
    
    effectiveness = calculate_governance_effectiveness(before_df, after_df, project)
    
    return jsonify(effectiveness)

@app.route('/api/ranking', methods=['GET'])
def api_ranking():
    from utils import calculate_region_ranking
    
    stations = MonitoringStation.query.filter_by(status='active').all()
    
    if not stations:
        return jsonify({'error': 'No active stations found'}), 404
    
    rankings = []
    
    for station in stations:
        data = EnvironmentalData.query.filter_by(station_id=station.id).order_by(EnvironmentalData.timestamp.desc()).limit(30).all()
        
        if not data:
            continue
        
        df = pd.DataFrame([{
            'timestamp': d.timestamp,
            'water_ph': d.water_ph,
            'water_do': d.water_do,
            'water_cod': d.water_cod,
            'water_nh3n': d.water_nh3n,
            'air_pm25': d.air_pm25,
            'air_pm10': d.air_pm10,
            'air_so2': d.air_so2,
            'air_no2': d.air_no2,
            'air_o3': d.air_o3,
            'air_co': d.air_co
        } for d in data])
        
        score_info = calculate_region_ranking(df, station.name)
        rankings.append(score_info)
    
    rankings.sort(key=lambda x: x['overall_score'], reverse=True)
    
    for i, r in enumerate(rankings):
        r['rank'] = i + 1
    
    return jsonify(rankings)

@app.route('/api/trend-data', methods=['GET'])
def api_trend_data():
    station_id = request.args.get('station_id')
    days = int(request.args.get('days', 30))
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    
    query = EnvironmentalData.query.filter(
        EnvironmentalData.timestamp >= start_date,
        EnvironmentalData.timestamp <= end_date
    )
    
    if station_id:
        query = query.filter_by(station_id=int(station_id))
    
    data = query.order_by(EnvironmentalData.timestamp).all()
    
    if not data:
        return jsonify({'error': 'No data found'}), 404
    
    df = pd.DataFrame([{
        'timestamp': d.timestamp,
        'station_id': d.station_id,
        'station_name': d.station.name if d.station else None,
        'water_ph': d.water_ph,
        'water_do': d.water_do,
        'water_cod': d.water_cod,
        'water_nh3n': d.water_nh3n,
        'air_pm25': d.air_pm25,
        'air_pm10': d.air_pm10,
        'air_so2': d.air_so2,
        'air_no2': d.air_no2,
        'air_o3': d.air_o3,
        'air_co': d.air_co
    } for d in data])
    
    df['date'] = df['timestamp'].dt.date
    daily_avg = df.groupby('date').mean(numeric_only=True).reset_index()
    
    trend_data = {
        'dates': daily_avg['date'].astype(str).tolist(),
        'water_ph': daily_avg['water_ph'].tolist(),
        'water_do': daily_avg['water_do'].tolist(),
        'water_cod': daily_avg['water_cod'].tolist(),
        'water_nh3n': daily_avg['water_nh3n'].tolist(),
        'air_pm25': daily_avg['air_pm25'].tolist(),
        'air_pm10': daily_avg['air_pm10'].tolist(),
        'air_so2': daily_avg['air_so2'].tolist(),
        'air_no2': daily_avg['air_no2'].tolist(),
        'air_o3': daily_avg['air_o3'].tolist(),
        'air_co': daily_avg['air_co'].tolist()
    }
    
    return jsonify(trend_data)

def check_alerts(env_data):
    thresholds = {
        'air_pm25': {'warning': 75, 'danger': 150},
        'air_pm10': {'warning': 150, 'danger': 250},
        'air_so2': {'warning': 150, 'danger': 500},
        'air_no2': {'warning': 100, 'danger': 200},
        'air_o3': {'warning': 160, 'danger': 200},
        'water_cod': {'warning': 30, 'danger': 50},
        'water_nh3n': {'warning': 1.5, 'danger': 2.5},
        'water_ph': {'warning_low': 6, 'warning_high': 9}
    }
    
    alerts = []
    
    if env_data.air_pm25 and env_data.air_pm25 > thresholds['air_pm25']['danger']:
        alerts.append(('PM2.5', 'danger', f'PM2.5浓度严重超标: {env_data.air_pm25} μg/m³'))
    elif env_data.air_pm25 and env_data.air_pm25 > thresholds['air_pm25']['warning']:
        alerts.append(('PM2.5', 'warning', f'PM2.5浓度超标: {env_data.air_pm25} μg/m³'))
    
    if env_data.air_pm10 and env_data.air_pm10 > thresholds['air_pm10']['danger']:
        alerts.append(('PM10', 'danger', f'PM10浓度严重超标: {env_data.air_pm10} μg/m³'))
    elif env_data.air_pm10 and env_data.air_pm10 > thresholds['air_pm10']['warning']:
        alerts.append(('PM10', 'warning', f'PM10浓度超标: {env_data.air_pm10} μg/m³'))
    
    if env_data.air_so2 and env_data.air_so2 > thresholds['air_so2']['danger']:
        alerts.append(('SO2', 'danger', f'二氧化硫浓度严重超标: {env_data.air_so2} μg/m³'))
    elif env_data.air_so2 and env_data.air_so2 > thresholds['air_so2']['warning']:
        alerts.append(('SO2', 'warning', f'二氧化硫浓度超标: {env_data.air_so2} μg/m³'))
    
    if env_data.air_no2 and env_data.air_no2 > thresholds['air_no2']['danger']:
        alerts.append(('NO2', 'danger', f'二氧化氮浓度严重超标: {env_data.air_no2} μg/m³'))
    elif env_data.air_no2 and env_data.air_no2 > thresholds['air_no2']['warning']:
        alerts.append(('NO2', 'warning', f'二氧化氮浓度超标: {env_data.air_no2} μg/m³'))
    
    if env_data.water_cod and env_data.water_cod > thresholds['water_cod']['danger']:
        alerts.append(('COD', 'danger', f'化学需氧量严重超标: {env_data.water_cod} mg/L'))
    elif env_data.water_cod and env_data.water_cod > thresholds['water_cod']['warning']:
        alerts.append(('COD', 'warning', f'化学需氧量超标: {env_data.water_cod} mg/L'))
    
    if env_data.water_nh3n and env_data.water_nh3n > thresholds['water_nh3n']['danger']:
        alerts.append(('NH3N', 'danger', f'氨氮浓度严重超标: {env_data.water_nh3n} mg/L'))
    elif env_data.water_nh3n and env_data.water_nh3n > thresholds['water_nh3n']['warning']:
        alerts.append(('NH3N', 'warning', f'氨氮浓度超标: {env_data.water_nh3n} mg/L'))
    
    if env_data.water_ph:
        if env_data.water_ph < thresholds['water_ph']['warning_low']:
            alerts.append(('pH', 'warning', f'水体pH值偏低: {env_data.water_ph}'))
        elif env_data.water_ph > thresholds['water_ph']['warning_high']:
            alerts.append(('pH', 'warning', f'水体pH值偏高: {env_data.water_ph}'))
    
    for alert_type, level, message in alerts:
        existing_alert = Alert.query.filter_by(
            station_id=env_data.station_id,
            type=alert_type,
            resolved=False
        ).first()
        
        if not existing_alert:
            new_alert = Alert(
                station_id=env_data.station_id,
                type=alert_type,
                message=message,
                level=level
            )
            db.session.add(new_alert)
    
    db.session.commit()

@app.route('/api/carbon-monitoring', methods=['GET', 'POST'])
def api_carbon_monitoring():
    if request.method == 'GET':
        params, error = validate_query_params(request.args, ['station_id', 'start_date', 'end_date'])
        if error:
            return jsonify(error), 400
        
        query = CarbonMonitoringData.query
        
        station_id = params.get('station_id')
        start_date = params.get('start_date')
        end_date = params.get('end_date')
        
        if station_id is not None:
            query = query.filter_by(station_id=station_id)
        if start_date:
            query = query.filter(CarbonMonitoringData.timestamp >= start_date)
        if end_date:
            query = query.filter(CarbonMonitoringData.timestamp <= end_date + timedelta(days=1))
        
        data = query.order_by(CarbonMonitoringData.timestamp.desc()).all()
        
        return jsonify([{
            'id': d.id,
            'station_id': d.station_id,
            'station_name': d.station.name if d.station else None,
            'timestamp': d.timestamp.isoformat(),
            'co2_concentration': d.co2_concentration,
            'ch4_concentration': d.ch4_concentration,
            'n2o_concentration': d.n2o_concentration,
            'co2_emission': d.co2_emission,
            'ch4_emission': d.ch4_emission,
            'n2o_emission': d.n2o_emission,
            'co2_equivalent': d.co2_equivalent
        } for d in data])
    
    elif request.method == 'POST':
        validated_data, error = validate_json_body(CARBON_MONITORING_SCHEMA)
        if error:
            return jsonify(error), 400
        
        station = MonitoringStation.query.get(validated_data['station_id'])
        if not station:
            return jsonify({
                'success': False,
                'error': 'Station not found',
                'errors': [{'field': 'station_id', 'message': '监测站点不存在', 'value': validated_data['station_id']}]
            }), 404
        
        co2_emission = validated_data.get('co2_emission', 0) or 0
        ch4_emission = validated_data.get('ch4_emission', 0) or 0
        n2o_emission = validated_data.get('n2o_emission', 0) or 0
        
        co2_equivalent = co2_emission + ch4_emission * 28 + n2o_emission * 265
        timestamp = validated_data.get('timestamp') or datetime.now()
        
        carbon_data = CarbonMonitoringData(
            station_id=validated_data['station_id'],
            timestamp=timestamp,
            co2_concentration=validated_data.get('co2_concentration'),
            ch4_concentration=validated_data.get('ch4_concentration'),
            n2o_concentration=validated_data.get('n2o_concentration'),
            co2_emission=co2_emission,
            ch4_emission=ch4_emission,
            n2o_emission=n2o_emission,
            co2_equivalent=co2_equivalent
        )
        db.session.add(carbon_data)
        db.session.commit()
        
        return jsonify({'success': True, 'id': carbon_data.id, 'co2_equivalent': co2_equivalent}), 201

@app.route('/api/carbon-flow', methods=['GET', 'POST'])
def api_carbon_flow():
    if request.method == 'GET':
        params, error = validate_query_params(request.args, ['year', 'region'])
        if error:
            return jsonify(error), 400
        
        query = CarbonFlowData.query
        
        year = params.get('year')
        region = params.get('region')
        
        if year is not None:
            query = query.filter_by(year=year)
        if region:
            query = query.filter_by(region=region)
        
        data = query.all()
        
        return jsonify([{
            'id': d.id,
            'year': d.year,
            'month': d.month,
            'region': d.region,
            'source_type': d.source_type,
            'energy_type': d.energy_type,
            'sector': d.sector,
            'co2_emission': d.co2_emission,
            'ch4_emission': d.ch4_emission,
            'n2o_emission': d.n2o_emission,
            'total_co2e': d.total_co2e
        } for d in data])
    
    elif request.method == 'POST':
        validated_data, error = validate_json_body(CARBON_FLOW_SCHEMA)
        if error:
            return jsonify(error), 400
        
        co2_emission = validated_data.get('co2_emission', 0) or 0
        ch4_emission = validated_data.get('ch4_emission', 0) or 0
        n2o_emission = validated_data.get('n2o_emission', 0) or 0
        
        total_co2e = co2_emission + ch4_emission * 28 + n2o_emission * 265
        
        flow_data = CarbonFlowData(
            year=validated_data['year'],
            month=validated_data.get('month'),
            region=validated_data.get('region'),
            source_type=validated_data.get('source_type'),
            energy_type=validated_data.get('energy_type'),
            sector=validated_data.get('sector'),
            co2_emission=co2_emission,
            ch4_emission=ch4_emission,
            n2o_emission=n2o_emission,
            total_co2e=total_co2e
        )
        db.session.add(flow_data)
        db.session.commit()
        
        return jsonify({'success': True, 'id': flow_data.id}), 201

@app.route('/api/regional-carbon-stats', methods=['GET', 'POST'])
def api_regional_carbon_stats():
    if request.method == 'GET':
        params, error = validate_query_params(request.args, ['region', 'year'])
        if error:
            return jsonify(error), 400
        
        query = RegionalCarbonStats.query
        
        region = params.get('region')
        year = params.get('year')
        
        if region:
            query = query.filter_by(region=region)
        if year is not None:
            query = query.filter_by(year=year)
        
        data = query.order_by(RegionalCarbonStats.year.desc()).all()
        
        return jsonify([{
            'id': d.id,
            'region': d.region,
            'year': d.year,
            'total_co2_emission': d.total_co2_emission,
            'total_ch4_emission': d.total_ch4_emission,
            'total_n2o_emission': d.total_n2o_emission,
            'total_co2e': d.total_co2e,
            'gdp_value': d.gdp_value,
            'carbon_intensity': d.carbon_intensity,
            'carbon_sequestration': d.carbon_sequestration,
            'net_emission': d.net_emission
        } for d in data])
    
    elif request.method == 'POST':
        validated_data, error = validate_json_body(REGIONAL_CARBON_STATS_SCHEMA)
        if error:
            return jsonify(error), 400
        
        total_co2 = validated_data.get('total_co2_emission', 0) or 0
        total_ch4 = validated_data.get('total_ch4_emission', 0) or 0
        total_n2o = validated_data.get('total_n2o_emission', 0) or 0
        gdp = validated_data.get('gdp_value')
        carbon_sequestration = validated_data.get('carbon_sequestration', 0) or 0
        
        total_co2e = total_co2 + total_ch4 * 28 + total_n2o * 265
        carbon_intensity = (total_co2e / gdp * 10000) if gdp and gdp > 0 else None
        net_emission = total_co2e - carbon_sequestration
        
        stats = RegionalCarbonStats(
            region=validated_data['region'],
            year=validated_data['year'],
            total_co2_emission=total_co2,
            total_ch4_emission=total_ch4,
            total_n2o_emission=total_n2o,
            total_co2e=total_co2e,
            gdp_value=gdp,
            carbon_intensity=carbon_intensity,
            carbon_sequestration=carbon_sequestration,
            net_emission=net_emission
        )
        db.session.add(stats)
        db.session.commit()
        
        return jsonify({
            'success': True, 
            'id': stats.id,
            'total_co2e': total_co2e,
            'carbon_intensity': carbon_intensity,
            'net_emission': net_emission
        }), 201

@app.route('/api/carbon-dashboard-data', methods=['GET'])
def api_carbon_dashboard_data():
    year = request.args.get('year', datetime.now().year, type=int)
    region = request.args.get('region')
    
    from utils import (
        NATIONAL_CARBON_INTENSITY_2025, 
        FOREST_CARBON_SEQUESTRATION_RATE,
        calculate_carbon_sequestration
    )
    
    stats_query = RegionalCarbonStats.query.filter_by(year=year)
    if region:
        stats_query = stats_query.filter_by(region=region)
    stats = stats_query.first()
    
    flow_data = CarbonFlowData.query.filter_by(year=year).all()
    
    national_intensity = NATIONAL_CARBON_INTENSITY_2025
    
    result = {
        'year': year,
        'national_carbon_intensity': national_intensity,
        'regional_stats': None,
        'carbon_flow_sankey': None,
        'sector_emissions': None,
        'carbon_sequestration_info': {
            'forest_rate_per_ha': FOREST_CARBON_SEQUESTRATION_RATE['forest'],
            'grassland_rate_per_ha': FOREST_CARBON_SEQUESTRATION_RATE['grassland'],
            'wetland_rate_per_ha': FOREST_CARBON_SEQUESTRATION_RATE['wetland']
        }
    }
    
    if stats:
        result['regional_stats'] = {
            'region': stats.region,
            'total_co2e': stats.total_co2e,
            'gdp_value': stats.gdp_value,
            'carbon_intensity': stats.carbon_intensity,
            'carbon_intensity_vs_national': {
                'difference': stats.carbon_intensity - national_intensity if stats.carbon_intensity else None,
                'ratio': stats.carbon_intensity / national_intensity * 100 if stats.carbon_intensity and national_intensity else None
            },
            'carbon_sequestration': stats.carbon_sequestration,
            'net_emission': stats.net_emission
        }
    
    if flow_data:
        energy_sectors = {}
        for item in flow_data:
            sector = item.sector or '其他'
            if sector not in energy_sectors:
                energy_sectors[sector] = {
                    'co2': 0, 'ch4': 0, 'n2o': 0, 'co2e': 0
                }
            energy_sectors[sector]['co2'] += item.co2_emission or 0
            energy_sectors[sector]['ch4'] += item.ch4_emission or 0
            energy_sectors[sector]['n2o'] += item.n2o_emission or 0
            energy_sectors[sector]['co2e'] += item.total_co2e or 0
        
        result['sector_emissions'] = energy_sectors
        
        sankey_nodes = []
        sankey_links = []
        node_index = {}
        idx = 0
        
        energy_types = ['煤炭', '石油', '天然气', '电力', '可再生能源']
        sectors = ['能源生产', '工业', '交通', '建筑', '农业']
        
        for et in energy_types:
            node_index[et] = idx
            sankey_nodes.append({'name': et})
            idx += 1
        
        for s in sectors:
            node_index[s] = idx
            sankey_nodes.append({'name': s})
            idx += 1
        
        node_index['碳排放'] = idx
        sankey_nodes.append({'name': '碳排放'})
        
        sample_flows = [
            {'source': '煤炭', 'target': '能源生产', 'value': 4500},
            {'source': '石油', 'target': '能源生产', 'value': 1200},
            {'source': '天然气', 'target': '能源生产', 'value': 800},
            {'source': '可再生能源', 'target': '能源生产', 'value': 500},
            {'source': '煤炭', 'target': '工业', 'value': 3000},
            {'source': '石油', 'target': '工业', 'value': 1500},
            {'source': '电力', 'target': '工业', 'value': 2000},
            {'source': '石油', 'target': '交通', 'value': 2500},
            {'source': '电力', 'target': '交通', 'value': 300},
            {'source': '天然气', 'target': '建筑', 'value': 600},
            {'source': '电力', 'target': '建筑', 'value': 1200},
            {'source': '能源生产', 'target': '碳排放', 'value': 5500},
            {'source': '工业', 'target': '碳排放', 'value': 4200},
            {'source': '交通', 'target': '碳排放', 'value': 2000},
            {'source': '建筑', 'target': '碳排放', 'value': 1100},
        ]
        
        for flow in sample_flows:
            if flow['source'] in node_index and flow['target'] in node_index:
                sankey_links.append({
                    'source': node_index[flow['source']],
                    'target': node_index[flow['target']],
                    'value': flow['value']
                })
        
        result['carbon_flow_sankey'] = {
            'nodes': sankey_nodes,
            'links': sankey_links
        }
    
    return jsonify(result)

@app.route('/api/carbon-sequestration-calculate', methods=['POST'])
def api_calculate_carbon_sequestration():
    from utils import calculate_carbon_sequestration
    
    validated_data, error = validate_json_body(CARBON_SEQUESTRATION_CALC_SCHEMA)
    if error:
        return jsonify(error), 400
    
    forest_area = validated_data.get('forest_area', 0) or 0
    grassland_area = validated_data.get('grassland_area', 0) or 0
    wetland_area = validated_data.get('wetland_area', 0) or 0
    years = validated_data.get('years', 1) or 1
    project_type = validated_data.get('project_type')
    project_area = validated_data.get('project_area', 0) or 0
    
    result = calculate_carbon_sequestration(
        forest_area=forest_area,
        grassland_area=grassland_area,
        wetland_area=wetland_area,
        project_type=project_type,
        project_area=project_area,
        years=years
    )
    
    return jsonify(result)

def init_db():
    db.create_all()
    
    if MonitoringStation.query.count() == 0:
        sample_stations = [
            MonitoringStation(name='东河监测站', location='东乡镇', type='water_air', status='active'),
            MonitoringStation(name='西湖监测站', location='西村镇', type='water_air', status='active'),
            MonitoringStation(name='南湾监测站', location='南湾乡', type='water_air', status='active'),
            MonitoringStation(name='北岭监测站', location='北岭镇', type='water_air', status='active')
        ]
        for s in sample_stations:
            db.session.add(s)
        db.session.commit()
        print('Sample stations created.')
    
    if RegionalCarbonStats.query.count() == 0:
        sample_stats = [
            RegionalCarbonStats(
                region='本乡镇',
                year=2025,
                total_co2_emission=125000,
                total_ch4_emission=1200,
                total_n2o_emission=45,
                total_co2e=125000 + 1200*28 + 45*265,
                gdp_value=285000,
                carbon_intensity=(125000 + 1200*28 + 45*265) / 285000 * 10000,
                carbon_sequestration=15000,
                net_emission=(125000 + 1200*28 + 45*265) - 15000
            ),
            RegionalCarbonStats(
                region='本乡镇',
                year=2024,
                total_co2_emission=132000,
                total_ch4_emission=1350,
                total_n2o_emission=48,
                total_co2e=132000 + 1350*28 + 48*265,
                gdp_value=268000,
                carbon_intensity=(132000 + 1350*28 + 48*265) / 268000 * 10000,
                carbon_sequestration=14200,
                net_emission=(132000 + 1350*28 + 48*265) - 14200
            )
        ]
        for s in sample_stats:
            db.session.add(s)
        db.session.commit()
        print('Sample regional carbon stats created.')
    
    if CarbonFlowData.query.count() == 0:
        sample_flows = [
            CarbonFlowData(year=2025, month=1, region='本乡镇', source_type='化石燃料', energy_type='煤炭', sector='能源生产', co2_emission=12000, total_co2e=12000),
            CarbonFlowData(year=2025, month=1, region='本乡镇', source_type='化石燃料', energy_type='石油', sector='能源生产', co2_emission=3500, total_co2e=3500),
            CarbonFlowData(year=2025, month=1, region='本乡镇', source_type='化石燃料', energy_type='天然气', sector='能源生产', co2_emission=2200, total_co2e=2200),
            CarbonFlowData(year=2025, month=1, region='本乡镇', source_type='化石燃料', energy_type='煤炭', sector='工业', co2_emission=8500, total_co2e=8500),
            CarbonFlowData(year=2025, month=1, region='本乡镇', source_type='化石燃料', energy_type='石油', sector='工业', co2_emission=4200, total_co2e=4200),
            CarbonFlowData(year=2025, month=1, region='本乡镇', source_type='化石燃料', energy_type='石油', sector='交通', co2_emission=6800, total_co2e=6800),
            CarbonFlowData(year=2025, month=1, region='本乡镇', source_type='化石燃料', energy_type='天然气', sector='建筑', co2_emission=1800, total_co2e=1800),
            CarbonFlowData(year=2025, month=1, region='本乡镇', source_type='农业活动', energy_type=None, sector='农业', ch4_emission=95, n2o_emission=3.5, total_co2e=95*28 + 3.5*265),
        ]
        for f in sample_flows:
            db.session.add(f)
        db.session.commit()
        print('Sample carbon flow data created.')

if __name__ == '__main__':
    with app.app_context():
        init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)
