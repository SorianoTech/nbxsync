from django.test import TestCase
from django.contrib.contenttypes.models import ContentType
from unittest.mock import Mock, patch

from dcim.models import Device, DeviceType, Manufacturer, DeviceRole, Site
from virtualization.models import VirtualMachine, Cluster, ClusterType
from extras.models import Tag

from nbxsync.models import ZabbixServer, ZabbixServerAssignment
from nbxsync.settings import DeviceFilterConfig
from nbxsync.utils.device_filter import apply_device_filter, should_sync_device


class DeviceFilterTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        # Create test data
        cls.site = Site.objects.create(name='Test Site', slug='test-site')
        cls.manufacturer = Manufacturer.objects.create(name='Test Manufacturer', slug='test-manufacturer')
        cls.device_type = DeviceType.objects.create(
            manufacturer=cls.manufacturer,
            model='Test Model',
            slug='test-model'
        )
        cls.device_role = DeviceRole.objects.create(name='Test Role', slug='test-role')
        
        # Create devices with different statuses
        cls.device_active = Device.objects.create(
            name='device-active',
            device_type=cls.device_type,
            role=cls.device_role,
            site=cls.site,
            status='active'
        )
        
        cls.device_planned = Device.objects.create(
            name='device-planned',
            device_type=cls.device_type,
            role=cls.device_role,
            site=cls.site,
            status='planned'
        )
        
        cls.device_offline = Device.objects.create(
            name='device-offline',
            device_type=cls.device_type,
            role=cls.device_role,
            site=cls.site,
            status='offline'
        )
        
        # Create tags
        cls.tag_monitored = Tag.objects.create(name='monitorizado', slug='monitorizado')
        cls.tag_production = Tag.objects.create(name='production', slug='production')
        cls.tag_test = Tag.objects.create(name='test', slug='test')
        
        # Assign tags to devices
        cls.device_active.tags.add(cls.tag_monitored, cls.tag_production)
        cls.device_planned.tags.add(cls.tag_test)
        # device_offline has no tags
        
        # Create Zabbix server and assignments
        cls.zabbix_server = ZabbixServer.objects.create(
            name='Test Zabbix Server',
            url='http://zabbix.test.com',
            username='admin',
            password='password'
        )
        
        device_ct = ContentType.objects.get_for_model(Device)
        
        cls.assignment_active = ZabbixServerAssignment.objects.create(
            zabbixserver=cls.zabbix_server,
            assigned_object_type=device_ct,
            assigned_object_id=cls.device_active.pk
        )
        
        cls.assignment_planned = ZabbixServerAssignment.objects.create(
            zabbixserver=cls.zabbix_server,
            assigned_object_type=device_ct,
            assigned_object_id=cls.device_planned.pk
        )
        
        cls.assignment_offline = ZabbixServerAssignment.objects.create(
            zabbixserver=cls.zabbix_server,
            assigned_object_type=device_ct,
            assigned_object_id=cls.device_offline.pk
        )

    def test_should_sync_device_no_filter(self):
        """Test that all devices sync when no filter is configured"""
        result = should_sync_device(self.device_active, None)
        self.assertTrue(result)
        
        result = should_sync_device(self.device_planned, None)
        self.assertTrue(result)
        
        result = should_sync_device(self.device_offline, None)
        self.assertTrue(result)

    def test_should_sync_device_tags_only(self):
        """Test filtering by tags only"""
        filter_config = DeviceFilterConfig(tags=['monitorizado'])
        
        # Device with monitored tag should sync
        result = should_sync_device(self.device_active, filter_config)
        self.assertTrue(result)
        
        # Device without monitored tag should not sync
        result = should_sync_device(self.device_planned, filter_config)
        self.assertFalse(result)
        
        result = should_sync_device(self.device_offline, filter_config)
        self.assertFalse(result)

    def test_should_sync_device_multiple_tags(self):
        """Test filtering with multiple tags (OR logic)"""
        filter_config = DeviceFilterConfig(tags=['monitorizado', 'test'])
        
        # Device with monitored tag should sync
        result = should_sync_device(self.device_active, filter_config)
        self.assertTrue(result)
        
        # Device with test tag should sync
        result = should_sync_device(self.device_planned, filter_config)
        self.assertTrue(result)
        
        # Device with no matching tags should not sync
        result = should_sync_device(self.device_offline, filter_config)
        self.assertFalse(result)

    def test_should_sync_device_status_only(self):
        """Test filtering by status only"""
        filter_config = DeviceFilterConfig(status=['active'])
        
        # Active device should sync
        result = should_sync_device(self.device_active, filter_config)
        self.assertTrue(result)
        
        # Non-active devices should not sync
        result = should_sync_device(self.device_planned, filter_config)
        self.assertFalse(result)
        
        result = should_sync_device(self.device_offline, filter_config)
        self.assertFalse(result)

    def test_should_sync_device_multiple_status(self):
        """Test filtering with multiple statuses"""
        filter_config = DeviceFilterConfig(status=['active', 'planned'])
        
        # Active device should sync
        result = should_sync_device(self.device_active, filter_config)
        self.assertTrue(result)
        
        # Planned device should sync
        result = should_sync_device(self.device_planned, filter_config)
        self.assertTrue(result)
        
        # Offline device should not sync
        result = should_sync_device(self.device_offline, filter_config)
        self.assertFalse(result)

    def test_should_sync_device_tags_and_status(self):
        """Test filtering with both tags and status (AND logic)"""
        filter_config = DeviceFilterConfig(tags=['monitorizado'], status=['active'])
        
        # Device with both monitored tag and active status should sync
        result = should_sync_device(self.device_active, filter_config)
        self.assertTrue(result)
        
        # Device with monitored tag but wrong status should not sync
        # (we need to create a device with monitored tag but not active status)
        device_monitored_planned = Device.objects.create(
            name='device-monitored-planned',
            device_type=self.device_type,
            role=self.device_role,
            site=self.site,
            status='planned'
        )
        device_monitored_planned.tags.add(self.tag_monitored)
        
        result = should_sync_device(device_monitored_planned, filter_config)
        self.assertFalse(result)
        
        # Device with active status but no monitored tag should not sync
        result = should_sync_device(self.device_planned, filter_config)
        self.assertFalse(result)

    def test_apply_device_filter_no_filter(self):
        """Test apply_device_filter with no filter configured"""
        queryset = ZabbixServerAssignment.objects.all()
        
        with patch('nbxsync.utils.device_filter.get_plugin_settings') as mock_settings:
            mock_settings.return_value.device_filter = None
            
            result = apply_device_filter(queryset)
            self.assertEqual(result.count(), 3)  # All assignments should be returned

    def test_apply_device_filter_with_tags(self):
        """Test apply_device_filter with tag filtering"""
        queryset = ZabbixServerAssignment.objects.all()
        
        with patch('nbxsync.utils.device_filter.get_plugin_settings') as mock_settings:
            mock_settings.return_value.device_filter = DeviceFilterConfig(tags=['monitorizado'])
            
            result = apply_device_filter(queryset)
            self.assertEqual(result.count(), 1)  # Only device_active should be returned
            self.assertEqual(result.first().assigned_object_id, self.device_active.pk)

    def test_apply_device_filter_with_status(self):
        """Test apply_device_filter with status filtering"""
        queryset = ZabbixServerAssignment.objects.all()
        
        with patch('nbxsync.utils.device_filter.get_plugin_settings') as mock_settings:
            mock_settings.return_value.device_filter = DeviceFilterConfig(status=['active', 'planned'])
            
            result = apply_device_filter(queryset)
            self.assertEqual(result.count(), 2)  # device_active and device_planned should be returned
            
            returned_ids = [assignment.assigned_object_id for assignment in result]
            self.assertIn(self.device_active.pk, returned_ids)
            self.assertIn(self.device_planned.pk, returned_ids)
            self.assertNotIn(self.device_offline.pk, returned_ids)