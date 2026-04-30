from datetime import datetime
from typing import Optional, Dict, Any, Tuple, List

class ValidationError(Exception):
    def __init__(self, field: str, message: str, value: Any = None):
        self.field = field
        self.message = message
        self.value = value
        super().__init__(f"Validation error for '{field}': {message}")

def create_error_response(errors: List[Dict[str, Any]], status_code: int = 400) -> Tuple[Dict, int]:
    return {
        'success': False,
        'error': 'Validation failed',
        'errors': errors,
        'timestamp': datetime.utcnow().isoformat()
    }, status_code

def validate_required(value: Any, field_name: str) -> Any:
    if value is None or value == '':
        raise ValidationError(field_name, '此字段为必填项', value)
    return value

def validate_string(value: Any, field_name: str, min_length: int = None, max_length: int = None, 
                     allow_empty: bool = False) -> Optional[str]:
    if value is None:
        if allow_empty:
            return None
        raise ValidationError(field_name, '此字段为必填项', value)
    
    if not isinstance(value, str):
        raise ValidationError(field_name, '必须是字符串类型', value)
    
    if not allow_empty and value.strip() == '':
        raise ValidationError(field_name, '不能为空字符串', value)
    
    if min_length is not None and len(value) < min_length:
        raise ValidationError(field_name, f'长度不能少于 {min_length} 个字符', value)
    
    if max_length is not None and len(value) > max_length:
        raise ValidationError(field_name, f'长度不能超过 {max_length} 个字符', value)
    
    return value.strip() if value else value

def validate_integer(value: Any, field_name: str, min_value: int = None, max_value: int = None,
                      allow_none: bool = False) -> Optional[int]:
    if value is None:
        if allow_none:
            return None
        raise ValidationError(field_name, '此字段为必填项', value)
    
    if isinstance(value, str):
        try:
            value = int(value)
        except (ValueError, TypeError):
            raise ValidationError(field_name, '必须是有效整数', value)
    
    if not isinstance(value, (int, float)):
        raise ValidationError(field_name, '必须是数字类型', value)
    
    if isinstance(value, float) and not value.is_integer():
        raise ValidationError(field_name, '必须是整数', value)
    
    value = int(value)
    
    if min_value is not None and value < min_value:
        raise ValidationError(field_name, f'不能小于 {min_value}', value)
    
    if max_value is not None and value > max_value:
        raise ValidationError(field_name, f'不能大于 {max_value}', value)
    
    return value

def validate_float(value: Any, field_name: str, min_value: float = None, max_value: float = None,
                    allow_none: bool = False, allow_negative: bool = True) -> Optional[float]:
    if value is None:
        if allow_none:
            return None
        raise ValidationError(field_name, '此字段为必填项', value)
    
    if isinstance(value, str):
        try:
            value = float(value)
        except (ValueError, TypeError):
            raise ValidationError(field_name, '必须是有效数字', value)
    
    if not isinstance(value, (int, float)):
        raise ValidationError(field_name, '必须是数字类型', value)
    
    value = float(value)
    
    if not allow_negative and value < 0:
        raise ValidationError(field_name, '不能为负数', value)
    
    if min_value is not None and value < min_value:
        raise ValidationError(field_name, f'不能小于 {min_value}', value)
    
    if max_value is not None and value > max_value:
        raise ValidationError(field_name, f'不能大于 {max_value}', value)
    
    return value

def validate_date(value: Any, field_name: str, allow_none: bool = False,
                   formats: List[str] = None) -> Optional[datetime]:
    if value is None:
        if allow_none:
            return None
        raise ValidationError(field_name, '此字段为必填项', value)
    
    if isinstance(value, datetime):
        return value
    
    if not isinstance(value, str):
        raise ValidationError(field_name, '必须是字符串或日期类型', value)
    
    if formats is None:
        formats = ['%Y-%m-%d', '%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M:%S']
    
    last_error = None
    for fmt in formats:
        try:
            return datetime.strptime(value, fmt)
        except ValueError as e:
            last_error = e
            continue
    
    raise ValidationError(field_name, f'日期格式无效，支持的格式: {", ".join(formats)}', value)

def validate_enum(value: Any, field_name: str, allowed_values: List[Any],
                   allow_none: bool = False) -> Any:
    if value is None:
        if allow_none:
            return None
        raise ValidationError(field_name, '此字段为必填项', value)
    
    if value not in allowed_values:
        raise ValidationError(field_name, f'必须是以下值之一: {", ".join(map(str, allowed_values))}', value)
    
    return value

def validate_boolean(value: Any, field_name: str, allow_none: bool = False) -> Optional[bool]:
    if value is None:
        if allow_none:
            return None
        raise ValidationError(field_name, '此字段为必填项', value)
    
    if isinstance(value, bool):
        return value
    
    if isinstance(value, str):
        value_lower = value.lower()
        if value_lower in ['true', '1', 'yes', 'on']:
            return True
        if value_lower in ['false', '0', 'no', 'off']:
            return False
        raise ValidationError(field_name, '无效的布尔值', value)
    
    if isinstance(value, (int, float)):
        return value == 1
    
    raise ValidationError(field_name, '必须是布尔类型', value)

class Validator:
    def __init__(self):
        self.errors: List[Dict[str, Any]] = []
    
    def has_errors(self) -> bool:
        return len(self.errors) > 0
    
    def add_error(self, field: str, message: str, value: Any = None):
        self.errors.append({
            'field': field,
            'message': message,
            'value': value
        })
    
    def validate(self, value: Any, field_name: str, rules: Dict[str, Any]) -> Any:
        try:
            result = value
            
            if rules.get('required', False):
                result = validate_required(result, field_name)
            
            if 'string' in rules:
                string_rules = rules['string']
                result = validate_string(
                    result, field_name,
                    min_length=string_rules.get('min_length'),
                    max_length=string_rules.get('max_length'),
                    allow_empty=string_rules.get('allow_empty', False)
                )
            
            if 'integer' in rules:
                int_rules = rules['integer']
                result = validate_integer(
                    result, field_name,
                    min_value=int_rules.get('min'),
                    max_value=int_rules.get('max'),
                    allow_none=int_rules.get('allow_none', False)
                )
            
            if 'float' in rules:
                float_rules = rules['float']
                result = validate_float(
                    result, field_name,
                    min_value=float_rules.get('min'),
                    max_value=float_rules.get('max'),
                    allow_none=float_rules.get('allow_none', False),
                    allow_negative=float_rules.get('allow_negative', True)
                )
            
            if 'enum' in rules:
                enum_rules = rules['enum']
                result = validate_enum(
                    result, field_name,
                    allowed_values=enum_rules['values'],
                    allow_none=enum_rules.get('allow_none', False)
                )
            
            if 'date' in rules:
                date_rules = rules['date']
                result = validate_date(
                    result, field_name,
                    allow_none=date_rules.get('allow_none', False),
                    formats=date_rules.get('formats')
                )
            
            if 'boolean' in rules:
                bool_rules = rules['boolean']
                result = validate_boolean(
                    result, field_name,
                    allow_none=bool_rules.get('allow_none', False)
                )
            
            return result
            
        except ValidationError as e:
            self.add_error(e.field, e.message, e.value)
            return value
    
    def validate_dict(self, data: Dict[str, Any], schema: Dict[str, Dict]) -> Dict[str, Any]:
        result = {}
        
        for field_name, rules in schema.items():
            value = data.get(field_name)
            result[field_name] = self.validate(value, field_name, rules)
        
        return result

STATION_SCHEMA = {
    'name': {
        'required': True,
        'string': {'min_length': 1, 'max_length': 100}
    },
    'location': {
        'string': {'max_length': 200, 'allow_empty': True, 'allow_none': True}
    },
    'type': {
        'enum': {
            'values': ['water_air', 'water', 'air'],
            'allow_none': True
        }
    },
    'status': {
        'enum': {
            'values': ['active', 'maintenance', 'inactive'],
            'allow_none': True
        }
    }
}

ENVIRONMENTAL_DATA_SCHEMA = {
    'station_id': {
        'required': True,
        'integer': {'min': 1}
    },
    'timestamp': {
        'date': {'allow_none': True}
    },
    'water_ph': {
        'float': {'min': 0, 'max': 14, 'allow_none': True, 'allow_negative': False}
    },
    'water_do': {
        'float': {'min': 0, 'max': 20, 'allow_none': True, 'allow_negative': False}
    },
    'water_cod': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    },
    'water_nh3n': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    },
    'air_pm25': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    },
    'air_pm10': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    },
    'air_so2': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    },
    'air_no2': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    },
    'air_o3': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    },
    'air_co': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    }
}

GOVERNANCE_PROJECT_SCHEMA = {
    'name': {
        'required': True,
        'string': {'min_length': 1, 'max_length': 200}
    },
    'description': {
        'string': {'allow_empty': True, 'allow_none': True}
    },
    'location': {
        'string': {'max_length': 200, 'allow_empty': True, 'allow_none': True}
    },
    'start_date': {
        'date': {'allow_none': True}
    },
    'end_date': {
        'date': {'allow_none': True}
    },
    'status': {
        'enum': {
            'values': ['planning', 'active', 'completed'],
            'allow_none': True
        }
    },
    'budget': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    },
    'expected_improvement': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    },
    'project_type': {
        'enum': {
            'values': ['afforestation', 'reforestation', 'agroforestry', 
                       'grassland_restoration', 'wetland_restoration', 
                       'soil_carbon_management', 'pollution_control',
                       'energy_efficiency', 'renewable_energy'],
            'allow_none': True
        }
    },
    'carbon_reduction_target': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    },
    'actual_carbon_reduction': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    },
    'carbon_sequestration': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    }
}

CARBON_MONITORING_SCHEMA = {
    'station_id': {
        'required': True,
        'integer': {'min': 1}
    },
    'timestamp': {
        'date': {'allow_none': True}
    },
    'co2_concentration': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    },
    'ch4_concentration': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    },
    'n2o_concentration': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    },
    'co2_emission': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    },
    'ch4_emission': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    },
    'n2o_emission': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    }
}

CARBON_FLOW_SCHEMA = {
    'year': {
        'required': True,
        'integer': {'min': 2000, 'max': 2100}
    },
    'month': {
        'integer': {'min': 1, 'max': 12, 'allow_none': True}
    },
    'region': {
        'string': {'max_length': 100, 'allow_empty': True, 'allow_none': True}
    },
    'source_type': {
        'enum': {
            'values': ['化石燃料', '农业活动', '工业生产', '交通运输', '废弃物处理', '土地利用变化'],
            'allow_none': True
        }
    },
    'energy_type': {
        'enum': {
            'values': ['煤炭', '石油', '天然气', '电力', '可再生能源'],
            'allow_none': True
        }
    },
    'sector': {
        'enum': {
            'values': ['能源生产', '工业', '交通', '建筑', '农业'],
            'allow_none': True
        }
    },
    'co2_emission': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    },
    'ch4_emission': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    },
    'n2o_emission': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    }
}

REGIONAL_CARBON_STATS_SCHEMA = {
    'region': {
        'required': True,
        'string': {'min_length': 1, 'max_length': 100}
    },
    'year': {
        'required': True,
        'integer': {'min': 2000, 'max': 2100}
    },
    'total_co2_emission': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    },
    'total_ch4_emission': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    },
    'total_n2o_emission': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    },
    'gdp_value': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    },
    'carbon_sequestration': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    }
}

CARBON_SEQUESTRATION_CALC_SCHEMA = {
    'forest_area': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    },
    'grassland_area': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    },
    'wetland_area': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    },
    'years': {
        'integer': {'min': 1, 'max': 100, 'allow_none': True}
    },
    'project_type': {
        'enum': {
            'values': ['afforestation', 'reforestation', 'agroforestry', 
                       'grassland_restoration', 'wetland_restoration', 
                       'soil_carbon_management'],
            'allow_none': True
        }
    },
    'project_area': {
        'float': {'min': 0, 'allow_none': True, 'allow_negative': False}
    }
}

QUERY_PARAM_SCHEMAS = {
    'station_id': {
        'integer': {'min': 1, 'allow_none': True}
    },
    'start_date': {
        'date': {'allow_none': True}
    },
    'end_date': {
        'date': {'allow_none': True}
    },
    'year': {
        'integer': {'min': 2000, 'max': 2100, 'allow_none': True}
    },
    'region': {
        'string': {'max_length': 100, 'allow_empty': True, 'allow_none': True}
    },
    'days': {
        'integer': {'min': 1, 'max': 3650, 'allow_none': True}
    }
}
