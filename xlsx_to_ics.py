#!/usr/bin/env python3
"""
Script to convert XLSX schedule files to ICS (iCalendar) format.
Reads all .xlsx files in the current directory and creates corresponding .ics files.
"""

import pandas as pd
from icalendar import Calendar, Event
from datetime import datetime, timedelta
import os
import glob
from pathlib import Path


def parse_date_time(date_str, time_str):
    """Parse date and time strings and return a datetime object."""
    # Date format: DD/MM/YYYY
    # Time format: HH:MM
    try:
        date_obj = datetime.strptime(date_str, '%d/%m/%Y')
        if time_str and pd.notna(time_str):
            time_obj = datetime.strptime(str(time_str), '%H:%M').time()
            return datetime.combine(date_obj.date(), time_obj)
        else:
            return date_obj
    except (ValueError, AttributeError) as e:
        print(f"Error parsing date/time: {date_str}, {time_str} - {e}")
        return None


def is_full_day(full_day_str):
    """Check if event is full day."""
    if pd.isna(full_day_str):
        return False
    return str(full_day_str).strip().lower() in ['да', 'yes', 'true', '1']


def xlsx_to_ics(xlsx_path, ics_path=None):
    """Convert an XLSX file to ICS format."""
    if ics_path is None:
        ics_path = Path(xlsx_path).with_suffix('.ics')
    
    print(f"Processing: {xlsx_path}")
    
    try:
        # Read the Excel file
        df = pd.read_excel(xlsx_path)
        
        # Create calendar
        cal = Calendar()
        cal.add('prodid', '-//XLSX to ICS Converter//EN')
        cal.add('version', '2.0')
        cal.add('calscale', 'GREGORIAN')
        cal.add('method', 'PUBLISH')
        
        # Process each row
        events_created = 0
        for idx, row in df.iterrows():
            try:
                # Get event data
                subject = str(row['Предмет']) if pd.notna(row['Предмет']) else 'No Subject'
                start_date = str(row['Дата начала']) if pd.notna(row['Дата начала']) else None
                start_time = str(row['Время начала (мск)']) if pd.notna(row['Время начала (мск)']) else None
                end_date = str(row['Дата окончания']) if pd.notna(row['Дата окончания']) else None
                end_time = str(row['Время окончания (мск)']) if pd.notna(row['Время окончания (мск)']) else None
                full_day = is_full_day(row.get('Полный день?', 'Нет'))
                description = str(row['Описание']) if pd.notna(row.get('Описание')) else ''
                location = str(row['Место проведение']) if pd.notna(row.get('Место проведение')) else ''
                
                # Parse dates and times
                dtstart = parse_date_time(start_date, start_time if not full_day else None)
                dtend = parse_date_time(end_date, end_time if not full_day else None)
                
                if dtstart is None:
                    print(f"  Skipping row {idx + 1}: Invalid start date/time")
                    continue
                
                # If no end date/time, assume 1 hour duration
                if dtend is None:
                    dtend = dtstart + timedelta(hours=1)
                
                # For full day events, set to start of day and end of next day
                if full_day:
                    dtstart = datetime.combine(dtstart.date(), datetime.min.time())
                    dtend = datetime.combine(dtend.date(), datetime.min.time()) + timedelta(days=1)
                
                # Create event
                event = Event()
                event.add('summary', subject)
                event.add('dtstart', dtstart)
                event.add('dtend', dtend)
                
                if description:
                    # Remove quotes if present
                    description = description.strip('"')
                    event.add('description', description)
                
                if location:
                    event.add('location', location)
                
                # Add timezone info (Moscow time - UTC+3)
                event.add('dtstart', dtstart)
                event.add('dtend', dtend)
                
                cal.add_component(event)
                events_created += 1
                
            except Exception as e:
                print(f"  Error processing row {idx + 1}: {e}")
                continue
        
        # Write ICS file
        with open(ics_path, 'wb') as f:
            f.write(cal.to_ical())
        
        print(f"  Created {ics_path} with {events_created} events")
        return True
        
    except Exception as e:
        print(f"Error processing {xlsx_path}: {e}")
        return False


def main():
    """Main function to process all XLSX files in current directory."""
    # Get current directory
    current_dir = Path.cwd()
    
    # Find all XLSX files
    xlsx_files = list(current_dir.glob('*.xlsx'))
    
    if not xlsx_files:
        print("No XLSX files found in current directory")
        return
    
    print(f"Found {len(xlsx_files)} XLSX file(s)")
    print()
    
    # Process each file
    success_count = 0
    for xlsx_file in xlsx_files:
        if xlsx_to_ics(xlsx_file):
            success_count += 1
        print()
    
    print(f"Successfully converted {success_count}/{len(xlsx_files)} file(s)")


if __name__ == '__main__':
    main()

