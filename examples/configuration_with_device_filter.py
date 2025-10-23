# Example NetBox configuration with device filtering
# This file shows how to configure device filtering in nbxSync

# Basic configuration with device filtering by tags and status
PLUGINS_CONFIG = {
    "nbxsync": {
        'sot': {
            'proxygroup': 'netbox',
            'proxy': 'zabbix',
            'macro': 'netbox',
            'host': 'netbox',
            'hostmacro': 'netbox',
            'hostgroup': 'netbox',
            'hostinterface': 'netbox',
            'hosttemplate': 'netbox',
            'maintenance': 'netbox',
        },
        'statusmapping': {
            'device': {
                'active': 'enabled',
                'planned': 'disabled',
                'failed': 'deleted',
                'staged': 'disabled',
                'offline': 'deleted',
                'inventory': 'deleted',
                'decommissioning': 'deleted',
            },
            'virtualmachine': {
                'offline': 'deleted',
                'active': 'enabled',
                'planned': 'enabled_in_maintenance',
                'paused': 'enabled_no_alerting',
                'failed': 'deleted',
            },
        },
        # Device filter configuration - OPTIONAL
        # Only devices matching these criteria will be synchronized to Zabbix
        'device_filter': {
            'tags': ['monitorizado'],        # Device must have at least one of these tags
            'status': ['active'],            # Device must have one of these statuses
        },
        'snmpconfig': {
            'snmp_community': '{$SNMP_COMMUNITY}',
            'snmp_authpass': '{$SNMP_AUTHPASS}',
            'snmp_privpass': '{$SNMP_PRIVPASS}',
        },
        'inheritance_chain': [
            ['role'],
            ['role', 'parent'],
            ['device_type'],
            ['platform'],
            ['device_type', 'manufacturer'],
            ['manufacturer'],
            ['cluster'],
            ['cluster', 'type'],
            ['type'],
        ],
        'backgroundsync': {
            'objects': {
                'enabled': True,
                'interval': 60,  # 1 hour
            },
            'templates': {
                'enabled': True,
                'interval': 1440,  # 24 hours
            },
            'proxies': {
                'enabled': True,
                'interval': 1440,  # 24 hours
            },
            'maintenance': {
                'enabled': True,
                'interval': 15,  # 15 minutes
            },
        },
        'no_alerting_tag': 'NO_ALERTING',
        'no_alerting_tag_value': '1',
        'maintenance_window_duration': 3600,  # 1 hour
    }
}

# Alternative configurations:

# 1. Filter by tags only (devices with any of these tags will be synchronized)
PLUGINS_CONFIG_TAGS_ONLY = {
    "nbxsync": {
        # ... other configuration ...
        'device_filter': {
            'tags': ['monitorizado', 'production', 'critical'],
        },
        # ... rest of configuration ...
    }
}

# 2. Filter by status only (devices with these statuses will be synchronized)
PLUGINS_CONFIG_STATUS_ONLY = {
    "nbxsync": {
        # ... other configuration ...
        'device_filter': {
            'status': ['active', 'planned'],
        },
        # ... rest of configuration ...
    }
}

# 3. No filtering (default behavior - all devices with ZabbixServerAssignment)
PLUGINS_CONFIG_NO_FILTER = {
    "nbxsync": {
        # ... other configuration ...
        # device_filter is not specified or set to None
        # ... rest of configuration ...
    }
}

# 4. Complex filtering example
PLUGINS_CONFIG_COMPLEX = {
    "nbxsync": {
        # ... other configuration ...
        'device_filter': {
            'tags': ['monitorizado', 'production'],  # Must have at least one of these tags
            'status': ['active', 'planned'],          # AND must have one of these statuses
        },
        # ... rest of configuration ...
    }
}