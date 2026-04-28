from extensions import db
from datetime import datetime

class MonitoringStation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    location = db.Column(db.String(200))
    type = db.Column(db.String(50))
    status = db.Column(db.String(20), default='active')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    environmental_data = db.relationship('EnvironmentalData', backref='station', lazy='dynamic')
    alerts = db.relationship('Alert', backref='station', lazy='dynamic')
    carbon_data = db.relationship('CarbonMonitoringData', backref='station', lazy='dynamic')

class EnvironmentalData(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    station_id = db.Column(db.Integer, db.ForeignKey('monitoring_station.id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    water_ph = db.Column(db.Float)
    water_do = db.Column(db.Float)
    water_cod = db.Column(db.Float)
    water_nh3n = db.Column(db.Float)
    
    air_pm25 = db.Column(db.Float)
    air_pm10 = db.Column(db.Float)
    air_so2 = db.Column(db.Float)
    air_no2 = db.Column(db.Float)
    air_o3 = db.Column(db.Float)
    air_co = db.Column(db.Float)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class CarbonMonitoringData(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    station_id = db.Column(db.Integer, db.ForeignKey('monitoring_station.id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    co2_concentration = db.Column(db.Float)
    ch4_concentration = db.Column(db.Float)
    n2o_concentration = db.Column(db.Float)
    
    co2_emission = db.Column(db.Float)
    ch4_emission = db.Column(db.Float)
    n2o_emission = db.Column(db.Float)
    
    co2_equivalent = db.Column(db.Float)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class CarbonFlowData(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    year = db.Column(db.Integer, nullable=False)
    month = db.Column(db.Integer)
    region = db.Column(db.String(100))
    
    source_type = db.Column(db.String(50))
    energy_type = db.Column(db.String(50))
    sector = db.Column(db.String(50))
    
    co2_emission = db.Column(db.Float)
    ch4_emission = db.Column(db.Float)
    n2o_emission = db.Column(db.Float)
    total_co2e = db.Column(db.Float)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class RegionalCarbonStats(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    region = db.Column(db.String(100), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    
    total_co2_emission = db.Column(db.Float)
    total_ch4_emission = db.Column(db.Float)
    total_n2o_emission = db.Column(db.Float)
    total_co2e = db.Column(db.Float)
    
    gdp_value = db.Column(db.Float)
    carbon_intensity = db.Column(db.Float)
    
    carbon_sequestration = db.Column(db.Float)
    net_emission = db.Column(db.Float)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class GovernanceProject(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    location = db.Column(db.String(200))
    start_date = db.Column(db.DateTime)
    end_date = db.Column(db.DateTime)
    status = db.Column(db.String(20), default='planning')
    budget = db.Column(db.Float)
    expected_improvement = db.Column(db.Float)
    
    project_type = db.Column(db.String(50))
    carbon_reduction_target = db.Column(db.Float)
    actual_carbon_reduction = db.Column(db.Float)
    carbon_sequestration = db.Column(db.Float)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Alert(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    station_id = db.Column(db.Integer, db.ForeignKey('monitoring_station.id'), nullable=False)
    type = db.Column(db.String(50), nullable=False)
    message = db.Column(db.String(500), nullable=False)
    level = db.Column(db.String(20), default='warning')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    resolved = db.Column(db.Boolean, default=False)
    resolved_at = db.Column(db.DateTime)
