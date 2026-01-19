import unittest
from io import StringIO
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from cli.main import (
    HealthcareEvent, 
    EventAggregator, 
    CSVProcessor
)


class TestEventAggregator(unittest.TestCase):
    
    def test_single_event(self):
        aggregator = EventAggregator()
        event = HealthcareEvent(
            patient_id='P001',
            event_time='2024-01-01T10:00:00',
            event_type='heart_rate',
            value='72'
        )
        
        aggregator.add_event(event)
        results = aggregator.get_results()
        
        self.assertEqual(results['patients']['P001']['heart_rate'], 1)
        self.assertEqual(results['totals']['heart_rate'], 1)
    
    def test_multiple_events_same_patient(self):
        aggregator = EventAggregator()
        
        events = [
            HealthcareEvent('P001', '2024-01-01T10:00:00', 'heart_rate', '72'),
            HealthcareEvent('P001', '2024-01-01T10:05:00', 'heart_rate', '75'),
            HealthcareEvent('P001', '2024-01-01T10:10:00', 'spo2', '98'),
        ]
        
        for event in events:
            aggregator.add_event(event)
        
        results = aggregator.get_results()
        
        self.assertEqual(results['patients']['P001']['heart_rate'], 2)
        self.assertEqual(results['patients']['P001']['spo2'], 1)
        self.assertEqual(results['totals']['heart_rate'], 2)
        self.assertEqual(results['totals']['spo2'], 1)
    
    def test_multiple_patients(self):
        aggregator = EventAggregator()
        
        events = [
            HealthcareEvent('P001', '2024-01-01T10:00:00', 'heart_rate', '72'),
            HealthcareEvent('P002', '2024-01-01T10:00:00', 'heart_rate', '68'),
            HealthcareEvent('P001', '2024-01-01T10:05:00', 'spo2', '98'),
        ]
        
        for event in events:
            aggregator.add_event(event)
        
        results = aggregator.get_results()
        
        self.assertEqual(len(results['patients']), 2)
        self.assertEqual(results['patients']['P001']['heart_rate'], 1)
        self.assertEqual(results['patients']['P002']['heart_rate'], 1)
        self.assertEqual(results['totals']['heart_rate'], 2)
    
    def test_merge_aggregators(self):
        agg1 = EventAggregator()
        agg1.add_event(HealthcareEvent('P001', '2024-01-01T10:00:00', 'heart_rate', '72'))
        agg1.add_event(HealthcareEvent('P001', '2024-01-01T10:05:00', 'heart_rate', '75'))
        
        agg2 = EventAggregator()
        agg2.add_event(HealthcareEvent('P001', '2024-01-01T10:10:00', 'heart_rate', '70'))
        agg2.add_event(HealthcareEvent('P002', '2024-01-01T10:00:00', 'spo2', '98'))
        
        agg1.merge(agg2)
        results = agg1.get_results()
        
        self.assertEqual(results['patients']['P001']['heart_rate'], 3)
        self.assertEqual(results['patients']['P002']['spo2'], 1)
        self.assertEqual(results['totals']['heart_rate'], 3)
        self.assertEqual(results['totals']['spo2'], 1)
    
    def test_empty_aggregator(self):
        aggregator = EventAggregator()
        results = aggregator.get_results()
        
        self.assertEqual(results['patients'], {})
        self.assertEqual(results['totals'], {})


class TestCSVProcessor(unittest.TestCase):
    
    def test_valid_csv_parsing(self):
        csv_data = """patient_id,event_time,event_type,value
P001,2024-01-01T10:00:00,heart_rate,72
P001,2024-01-01T10:05:00,spo2,98
P002,2024-01-01T10:00:00,heart_rate,68"""
        
        lines = csv_data.strip().split('\n')
        events = list(CSVProcessor.parse_csv_stream(iter(lines)))
        
        self.assertEqual(len(events), 3)
        self.assertEqual(events[0].patient_id, 'P001')
        self.assertEqual(events[0].event_type, 'heart_rate')
        self.assertEqual(events[1].event_type, 'spo2')
        self.assertEqual(events[2].patient_id, 'P002')
    
    def test_missing_columns(self):
        csv_data = """patient_id,event_time,value
P001,2024-01-01T10:00:00,72"""
        
        lines = csv_data.strip().split('\n')
        
        with self.assertRaises(ValueError) as context:
            list(CSVProcessor.parse_csv_stream(iter(lines)))
        
        self.assertIn('event_type', str(context.exception))
    
    def test_empty_csv(self):
        csv_data = """patient_id,event_time,event_type,value"""
        
        lines = csv_data.strip().split('\n')
        events = list(CSVProcessor.parse_csv_stream(iter(lines)))
        
        self.assertEqual(len(events), 0)
    
    def test_quoted_fields(self):
        csv_data = """patient_id,event_time,event_type,value
"P001","2024-01-01T10:00:00","heart_rate","72"
"P002","2024-01-01T10:05:00","spo2","98" """
        
        lines = csv_data.strip().split('\n')
        events = list(CSVProcessor.parse_csv_stream(iter(lines)))
        
        self.assertEqual(len(events), 2)
        self.assertEqual(events[0].patient_id, 'P001')
        self.assertEqual(events[0].value, '72')


if __name__ == '__main__':
    unittest.main()