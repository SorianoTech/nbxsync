from typing import List, Optional, Union
from django.contrib.contenttypes.models import ContentType
from django.db.models import QuerySet
from dcim.models import Device
from virtualization.models import VirtualMachine

from nbxsync.settings import get_plugin_settings

__all__ = ('apply_device_filter', 'should_sync_device')


def apply_device_filter(queryset: QuerySet) -> QuerySet:
    """
    Apply device filters based on plugin configuration.
    
    Args:
        queryset: QuerySet of ZabbixServerAssignment objects
        
    Returns:
        Filtered QuerySet based on device_filter configuration
    """
    plugin_settings = get_plugin_settings()
    device_filter = plugin_settings.device_filter
    
    # If no filter is configured, return all objects (current behavior)
    if not device_filter:
        return queryset
    
    # Get content types for Device and VirtualMachine
    device_ct = ContentType.objects.get_for_model(Device)
    vm_ct = ContentType.objects.get_for_model(VirtualMachine)
    
    # Filter assignments based on device criteria
    filtered_assignments = []
    
    for assignment in queryset:
        if assignment.assigned_object_type in [device_ct, vm_ct]:
            device = assignment.assigned_object
            if should_sync_device(device, device_filter):
                filtered_assignments.append(assignment.pk)
    
    return queryset.filter(pk__in=filtered_assignments)


def should_sync_device(device: Union[Device, VirtualMachine], device_filter) -> bool:
    """
    Check if a device should be synchronized based on filter criteria.
    
    Args:
        device: Device or VirtualMachine instance
        device_filter: DeviceFilterConfig instance
        
    Returns:
        True if device should be synchronized, False otherwise
    """
    if not device_filter:
        return True
    
    # Check status filter
    status_match = True
    if device_filter.status:
        status_match = str(device.status) in device_filter.status
    
    # Check tags filter
    tags_match = True
    if device_filter.tags:
        device_tags = [tag.name for tag in device.tags.all()]
        # Device must have AT LEAST one of the specified tags
        tags_match = any(tag in device_tags for tag in device_filter.tags)
    
    # Apply AND logic: device must match both conditions if both are specified
    return status_match and tags_match