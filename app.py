from flask import Flask, render_template, jsonify, request
from config import Config
from extensions import db
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

from models import MonitoringStation, EnvironmentalData, GovernanceProject, Alert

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
        data = request.get_json()
        station = MonitoringStation(
            name=data['name'],
            location=data['location'],
            type=data['type'],
            status=data.get('status', 'active')
        )
        db.session.add(station)
        db.session.commit()
        return jsonify({'success': True, 'id': station.id})

@app.route('/api/environmental-data', methods=['GET', 'POST'])
def api_environmental_data():
    if request.method == 'GET':
        station_id = request.args.get('station_id')
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        query = EnvironmentalData.query
        
        if station_id:
            query = query.filter_by(station_id=int(station_id))
        if start_date:
            query = query.filter(EnvironmentalData.timestamp >= datetime.strptime(start_date, '%Y-%m-%d'))
        if end_date:
            query = query.filter(EnvironmentalData.timestamp <= datetime.strptime(end_date, '%Y-%m-%d') + timedelta(days=1))
        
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
        data = request.get_json()
        env_data = EnvironmentalData(
            station_id=data['station_id'],
            timestamp=datetime.strptime(data['timestamp'], '%Y-%m-%d %H:%M:%S') if data.get('timestamp') else datetime.now(),
            water_ph=data.get('water_ph'),
            water_do=data.get('water_do'),
            water_cod=data.get('water_cod'),
            water_nh3n=data.get('water_nh3n'),
            air_pm25=data.get('air_pm25'),
            air_pm10=data.get('air_pm10'),
            air_so2=data.get('air_so2'),
            air_no2=data.get('air_no2'),
            air_o3=data.get('air_o3'),
            air_co=data.get('air_co')
        )
        db.session.add(env_data)
        db.session.commit()
        
        check_alerts(env_data)
        
        return jsonify({'success': True, 'id': env_data.id})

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
            'expected_improvement': p.expected_improvement
        } for p in projects])
    
    elif request.method == 'POST':
        data = request.get_json()
        project = GovernanceProject(
            name=data['name'],
            description=data.get('description'),
            location=data.get('location'),
            start_date=datetime.strptime(data['start_date'], '%Y-%m-%d') if data.get('start_date') else None,
            end_date=datetime.strptime(data['end_date'], '%Y-%m-%d') if data.get('end_date') else None,
            status=data.get('status', 'planning'),
            budget=data.get('budget'),
            expected_improvement=data.get('expected_improvement')
        )
        db.session.add(project)
        db.session.commit()
        return jsonify({'success': True, 'id': project.id})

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
    
    station_id = request.args.get('station_id')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    query = EnvironmentalData.query
    
    if station_id:
        query = query.filter_by(station_id=int(station_id))
    if start_date:
        query = query.filter(EnvironmentalData.timestamp >= datetime.strptime(start_date, '%Y-%m-%d'))
    if end_date:
        query = query.filter(EnvironmentalData.timestamp <= datetime.strptime(end_date, '%Y-%m-%d') + timedelta(days=1))
    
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

if __name__ == '__main__':
    with app.app_context():
        init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)
