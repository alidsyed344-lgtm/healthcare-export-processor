import argparse
import json
import sys
import urllib.request
import urllib.error
import csv
from collections import defaultdict
from typing import Dict, List, Any, Iterator
from contextlib import closing
from dataclasses import dataclass


@dataclass
class HealthcareEvent:
    """ here is the representation of a single healthcare event record we are processing"""
    patient_id: str
    event_time: str
    event_type: str
    value: str


class APIClient:
    """ Client for interacting with the mock server API"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url.rstrip('/')
    
    def get_export_detail(self, export_id: str) -> Dict[str, Any]:
        """Getting export details including download IDS"""
        url = f"{self.base_url}/api/export/{export_id}"
        
        try:
            with urllib.request.urlopen(url) as response:
                data = json.loads(response.read())
                return data['data']  
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise ValueError(f"Export '{export_id}' not found")
            raise Exception(f"Failed to fetch export: {e}")
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON response: {e}")
    
    def get_download_detail(self, export_id: str, download_id: str) -> Dict[str, Any]:
        """ download metadata"""
        url = f"{self.base_url}/api/export/{export_id}/{download_id}"
        
        try:
            with urllib.request.urlopen(url) as response:
                data = json.loads(response.read())
                return data['data']
        except urllib.error.HTTPError as e:
            raise Exception(f"Failed to fetch download detail: {e}")
    
    def stream_download_data(self, export_id: str, download_id: str) -> Iterator[str]:
        """Stream CSV data from a download"""
        url = f"{self.base_url}/api/export/{export_id}/{download_id}/data"
        
        try:
            with closing(urllib.request.urlopen(url)) as response:
                for line in response:
                    yield line.decode('utf-8').rstrip('\n\r')
        except urllib.error.HTTPError as e:
            raise Exception(f"Failed to download data: {e}")


class CSVProcessor:
    """Processes CSV data streams better"""
    
    @staticmethod
    def parse_csv_stream(lines: Iterator[str]) -> Iterator[HealthcareEvent]:
        """Parsing CSV lines into HealthcareEvent objects"""
        reader = csv.DictReader(lines)
        
        # Validating columns here
        required_columns = {'patient_id', 'event_time', 'event_type', 'value'}
        if reader.fieldnames is None:
            raise ValueError("CSV file has no header row")
        
        actual_columns = set(reader.fieldnames)
        missing_columns = required_columns - actual_columns
        if missing_columns:
            raise ValueError(f"CSV missing required columns: {missing_columns}")
        
        # Stream parse each row one by one
        for row in reader:
            yield HealthcareEvent(
                patient_id=row['patient_id'],
                event_time=row['event_time'],
                event_type=row['event_type'],
                value=row['value']
            )


class EventAggregator:
    """Aggregates healthcare event counts by patient and event type."""
    
    def __init__(self):
        # {patient_id: {event_type: count}}
        self.patient_counts: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
        self.total_counts: Dict[str, int] = defaultdict(int)
    
    def add_event(self, event: HealthcareEvent) -> None:
        """Add single event to the aggregator"""
        self.patient_counts[event.patient_id][event.event_type] += 1
        self.total_counts[event.event_type] += 1
    
    def merge(self, other: 'EventAggregator') -> None:
        """Merging another aggregator into this one"""
        for patient_id, event_counts in other.patient_counts.items():
            for event_type, count in event_counts.items():
                self.patient_counts[patient_id][event_type] += count
        
        for event_type, count in other.total_counts.items():
            self.total_counts[event_type] += count
    
    def get_results(self) -> Dict[str, Any]:
        """Getting aggregated results in the required output format"""
        patients_dict = {
            patient_id: dict(event_counts)
            for patient_id, event_counts in self.patient_counts.items()
        }
        
        return {
            "patients": patients_dict,
            "totals": dict(self.total_counts)
        }


class ExportProcessor:
    """Orchestrate the complete export processing workflow"""
    
    def __init__(self, api_client: APIClient):
        self.api_client = api_client
        self.csv_processor = CSVProcessor()
    
    def process_export(self, export_id: str) -> Dict[str, Any]:
        """Process a complete export by aggregating all downloads"""
        print(f"Fetching export info for '{export_id}'...", file=sys.stderr)
        
        # Getting export details
        export_detail = self.api_client.get_export_detail(export_id)
        download_ids = export_detail.get('download_ids', [])
        
        if not download_ids:
            raise ValueError(f"Export '{export_id}' has no downloads")
        
        print(f"Found {len(download_ids)} download(s) to process", file=sys.stderr)
        
        # main aggregator
        main_aggregator = EventAggregator()
        
        # processing each download
        for idx, download_id in enumerate(download_ids, start=1):
            print(f"Processing download {idx}/{len(download_ids)}: {download_id}", 
                  file=sys.stderr)
            
            # process this download
            download_aggregator = self._process_download(export_id, str(download_id))
            
            # Merge into main aggregator
            main_aggregator.merge(download_aggregator)
            
            print(f"  Completed download {idx}/{len(download_ids)}", file=sys.stderr)
        
        print(f"All downloads processed successfully", file=sys.stderr)
        
        return main_aggregator.get_results()
    
    def _process_download(self, export_id: str, download_id: str) -> EventAggregator:
        """Process a single download and return its aggregated counts"""
        aggregator = EventAggregator()
        
        lines = self.api_client.stream_download_data(export_id, download_id)
        
        events = self.csv_processor.parse_csv_stream(lines)
        
        event_count = 0
        for event in events:
            aggregator.add_event(event)
            event_count += 1
            
            if event_count % 100000 == 0:
                print(f"  Processed {event_count:,} records...", file=sys.stderr)
        
        print(f"  Total records processed: {event_count:,}", file=sys.stderr)
        
        return aggregator


def main() -> None:
    """Main entry point for the CLI"""
    parser = argparse.ArgumentParser(
        description="Process healthcare data exports and compute record counts"
    )
    parser.add_argument(
        "export_id",
        type=str,
        choices=["demo", "small", "large"],
        help="Export ID to process (demo, small, or large)",
    )
    parser.add_argument(
        "--base-url",
        type=str,
        default="http://localhost:8000",
        help="Base URL for the mock server (default: http://localhost:8000)",
    )
    parser.add_argument(
        "--output",
        type=str,
        help="Optional output file path (if not specified, prints to stdout)",
    )
    
    args = parser.parse_args()
    
    try:
        api_client = APIClient(base_url=args.base_url)
        processor = ExportProcessor(api_client=api_client)
        
        
        results = processor.process_export(export_id=args.export_id)
        
        output_json = json.dumps(results, indent=2, sort_keys=True)
        
        if args.output:
            with open(args.output, 'w') as f:
                f.write(output_json)
            print(f"Results written to {args.output}", file=sys.stderr)
        else:
            print(output_json)
            
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()