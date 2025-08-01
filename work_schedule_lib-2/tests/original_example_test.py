import datetime
import time
import os
import gc
import sys
import os

# Добавляем родительскую директорию в путь для импортов
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from work_schedule_lib import (
    WorkWeekSchedule,
    WorkDaySchedule,
    ShiftTypes,
    DaysOnWeek,
    WorkPeriod,
    WorkPeriodTypes,
)
from work_schedule_common import WorkScheduleCommon
from work_hours_cache import WorkHoursCache


def get_day_schedule(day_on_week: DaysOnWeek) -> WorkDaySchedule:
    return WorkDaySchedule(
        row_id=1,
        name="День рабочей недели",
        shift=ShiftTypes.DAY,
        day_on_week=day_on_week,
        periods=[
            WorkPeriod(
                row_id=1,
                begin=datetime.time(hour=8),
                finish=datetime.time(hour=12),
                work_period_type=WorkPeriodTypes.WORK,
            ),
            WorkPeriod(
                row_id=2,
                begin=datetime.time(hour=12),
                finish=datetime.time(hour=13),
                work_period_type=WorkPeriodTypes.LUNCH,
            ),
            WorkPeriod(
                row_id=3,
                begin=datetime.time(hour=13),
                finish=datetime.time(hour=17),
                work_period_type=WorkPeriodTypes.WORK,
            ),
        ],
    )


def create_work_schedule():
    """Создает рабочее расписание"""
    work_week_days = (
        DaysOnWeek.MONDAY,
        DaysOnWeek.TUESDAY,
        DaysOnWeek.WEDNESDAY,
        DaysOnWeek.THURSDAY,
        DaysOnWeek.FRIDAY,
    )

    work_days_schedule = [get_day_schedule(day_on_week=day_on_week) for day_on_week in work_week_days]

    return WorkScheduleCommon(
        row_id=1,
        name="Рабочий календарь с 08:00 до 17:00",
        work_weekends=[],
        work_week_schedule=WorkWeekSchedule(
            row_id=1,
            name="Пятидневная рабочая неделя для календаря c 08:00 до 17:00",
            work_days_schedule=work_days_schedule,
        ),
    )


def original_example_with_cache():
    """Оригинальный example.py с кэшированием"""
    
    gc.collect()
    
    operation_count = 10000
    start_datetime = datetime.datetime(year=2023, month=1, day=1)
    finish_datetime = datetime.datetime(year=2025, month=1, day=1)

    work_schedule = create_work_schedule()
    cache = WorkHoursCache("original_example_cache.pkl")

    total_work_seconds = 0
    
    start_time = time.time()
    for i in range(operation_count):
        period_seconds = 0
        current_date = start_datetime
        
        while current_date < finish_datetime:
            hours = cache.get_work_hours(work_schedule, current_date)
            if hours > 0:
                period_seconds += hours * 3600
            current_date += datetime.timedelta(days=1)
        
        total_work_seconds += period_seconds

    execution_time = time.time() - start_time
    
    cache.save_cache()
    
    print(f"С кэшем: {total_work_seconds / 60 / 60:.0f} часов, {execution_time:.3f} сек")
    
    return execution_time


def original_example_without_cache():
    """Оригинальный example.py БЕЗ кэширования"""
    
    gc.collect()
    
    operation_count = 10000
    start_datetime = datetime.datetime(year=2023, month=1, day=1)
    finish_datetime = datetime.datetime(year=2025, month=1, day=1)

    work_schedule = create_work_schedule()

    total_work_seconds = 0
    
    start_time = time.time()
    for i in range(operation_count):
        period_seconds = sum(
            (period_finish - period_start).total_seconds()
            for period_start, period_finish in work_schedule.iterate_over_work_periods(
                start_datetime=start_datetime, 
                finish_datetime=finish_datetime, 
                period_type=WorkPeriodTypes.WORK, 
                sorted_periods=True
            )
        )
        total_work_seconds += period_seconds

    execution_time = time.time() - start_time
    
    print(f"Без кэша: {total_work_seconds / 60 / 60:.0f} часов, {execution_time:.3f} сек")
    
    return execution_time


def main():
    cache_time = original_example_with_cache()
    no_cache_time = original_example_without_cache()
    
    print(f"Ускорение: {no_cache_time/cache_time:.1f}x")
    
    if os.path.exists("original_example_cache.pkl"):
        os.remove("original_example_cache.pkl")


if __name__ == '__main__':
    main() 