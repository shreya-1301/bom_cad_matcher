import re
from typing import List, Dict

def parse_step_file(file_path: str) -> List[Dict]:
    """Parse STEP file and return raw entities - enhanced for real CAD files"""
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
    
    entities = []
    for match in re.finditer(r'#(\d+)\s*=\s*(.*?);', content, re.DOTALL):
        entity = _parse_entity(match.group(1), match.group(2))
        if entity:
            entities.append(entity)
    return entities

def _parse_entity(entity_id: str, entity_def: str) -> Dict:
    """Parse individual STEP entity - enhanced parsing"""
    try:
        parts = [p.strip() for p in entity_def.split('(', 1)]
        entity_type = parts[0].strip()
        
        # Extract parameters more robustly
        if len(parts) > 1:
            param_str = parts[1].rstrip(')')
            parameters = _parse_parameters(param_str)
        else:
            parameters = []
        
        return {
            'id': entity_id,
            'type': entity_type,
            'parameters': parameters,
            'raw': f"#{entity_id} = {entity_def};"
        }
    except Exception as e:
        print(f"Error parsing entity {entity_id}: {e}")
        return None

def _parse_parameters(param_str: str) -> list:
    """Improved parameter parser that handles nested structures and real CAD data"""
    if not param_str.strip():
        return []
    
    params = []
    current = ""
    depth = 0
    in_string = False
    
    for char in param_str:
        if char == "'" and (len(current) == 0 or current[-1] != '\\'):
            in_string = not in_string
        
        if not in_string:
            if char in '([': 
                depth += 1
            elif char in ')]': 
                depth -= 1
            elif char == ',' and depth == 0:
                params.append(current.strip())
                current = ""
                continue
        
        current += char
    
    if current.strip():
        params.append(current.strip())
    
    return [_clean_param(p) for p in params]

def _clean_param(param: str):
    """Clean and convert parameters - enhanced for CAD data"""
    param = param.strip()
    
    # Handle quoted strings
    if param.startswith("'") and param.endswith("'"):
        return param[1:-1]
    
    # Handle entity references
    if param.startswith("#"): 
        return f"REF:{param[1:]}"
    
    # Handle numeric values
    if param.replace('.','',1).replace('-','',1).isdigit():
        return float(param) if '.' in param else int(param)
    
    # Handle special CAD values
    if param.upper() in ['TRUE', 'FALSE']:
        return param.upper() == 'TRUE'
    
    return param

def extract_step_components(step_data: List[Dict]) -> List[Dict]:
    """Enhanced component extraction for real CAD files"""
    components = []
    
    # Debug: Show what entity types we found
    entity_types = set(e['type'] for e in step_data)
    print(f"Found {len(step_data)} entities with types: {sorted(entity_types)}")
    
    # Look for various types of component definitions
    component_types = {
        'PRODUCT': 'description',
        'PRODUCT_DEFINITION': 'part_number', 
        'SHAPE_REPRESENTATION': 'footprint',
        'PRODUCT_CONTEXT': 'context',
        'PRODUCT_RELATED_PRODUCT_CATEGORY': 'category',
        'PRODUCT_DEFINITION_CONTEXT': 'definition_context',
        'PRODUCT_DEFINITION_FORMATION': 'formation',
        'PRODUCT_DEFINITION_SHAPE': 'shape_def',
        'REPRESENTATION': 'representation',
        'GEOMETRIC_REPRESENTATION_CONTEXT': 'geom_context'
    }
    
    # Build a map of entity references
    entity_map = {e['id']: e for e in step_data}
    
    for entity in step_data:
        comp = _extract_component_enhanced(entity, entity_map, component_types)
        if comp:
            components.append(comp)
    
    print(f"Extracted {len(components)} components")
    return components

def _extract_component_enhanced(entity: Dict, entity_map: Dict, component_types: Dict) -> Dict:
    """Extract component data from entity with enhanced logic for real CAD files"""
    if entity['type'] not in component_types:
        return None
        
    part_number = ''
    description = ''
    footprint = ''
    context = ''
    
    # Extract based on entity type
    if entity['type'] == 'PRODUCT_DEFINITION':
        # Look for part number in parameters
        for param in entity['parameters']:
            if isinstance(param, str) and param.strip() and not param.startswith('REF:'):
                part_number = param.strip()
                break
                
    elif entity['type'] == 'PRODUCT':
        # Look for description in parameters
        for param in entity['parameters']:
            if isinstance(param, str) and param.strip() and not param.startswith('REF:'):
                description = param.strip()
                break
                
    elif entity['type'] == 'SHAPE_REPRESENTATION':
        # Look for footprint/package info
        for param in entity['parameters']:
            if isinstance(param, str) and param.strip() and not param.startswith('REF:'):
                footprint = param.strip()
                break
    
    # Try to find related information through references
    for param in entity['parameters']:
        if isinstance(param, str) and param.startswith('REF:'):
            ref_id = param[4:]  # Remove 'REF:' prefix
            if ref_id in entity_map:
                ref_entity = entity_map[ref_id]
                # Extract additional info from referenced entity
                if ref_entity['type'] == 'PRODUCT' and not description:
                    for ref_param in ref_entity['parameters']:
                        if isinstance(ref_param, str) and ref_param.strip() and not ref_param.startswith('REF:'):
                            description = ref_param.strip()
                            break
                elif ref_entity['type'] == 'PRODUCT_DEFINITION' and not part_number:
                    for ref_param in ref_entity['parameters']:
                        if isinstance(ref_param, str) and ref_param.strip() and not ref_param.startswith('REF:'):
                            part_number = ref_param.strip()
                            break

    # Only return if we found meaningful data
    if part_number or description or footprint:
        return {
            'id': entity['id'],
            'type': entity['type'],
            'part_number': part_number,
            'description': description,
            'footprint': footprint,
            'context': context,
            'parameters': entity['parameters']
        }
    
    return None