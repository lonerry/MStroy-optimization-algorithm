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
    WorkWeekend,
    WorkWeekendPeriodUnitTypes,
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


def create_work_schedule_with_exceptions():
    """Создает рабочее расписание с исключениями"""
    work_week_days = (
        DaysOnWeek.MONDAY,
        DaysOnWeek.TUESDAY,
        DaysOnWeek.WEDNESDAY,
        DaysOnWeek.THURSDAY,
        DaysOnWeek.FRIDAY,
    )

    work_days_schedule = [get_day_schedule(day_on_week=day_on_week) for day_on_week in work_week_days]

    # Создаем исключения (выходные дни)
    work_weekends = [
        # Новый год
        WorkWeekend(
            row_id=1,
            name="Новый год",
            date_begin=datetime.datetime(2023, 1, 1),
            date_finish=datetime.datetime(2023, 1, 2),
        ),
        # Рождество
        WorkWeekend(
            row_id=2,
            name="Рождество",
            date_begin=datetime.datetime(2023, 1, 7),
            date_finish=datetime.datetime(2023, 1, 7),
        ),
        # 8 марта
        WorkWeekend(
            row_id=3,
            name="8 марта",
            date_begin=datetime.datetime(2023, 3, 8),
            date_finish=datetime.datetime(2023, 3, 8),
        ),
        # 1 мая
        WorkWeekend(
            row_id=4,
            name="1 мая",
            date_begin=datetime.datetime(2023, 5, 1),
            date_finish=datetime.datetime(2023, 5, 1),
        ),
        # 9 мая
        WorkWeekend(
            row_id=5,
            name="9 мая",
            date_begin=datetime.datetime(2023, 5, 9),
            date_finish=datetime.datetime(2023, 5, 9),
        ),
        # 12 июня
        WorkWeekend(
            row_id=6,
            name="12 июня",
            date_begin=datetime.datetime(2023, 6, 12),
            date_finish=datetime.datetime(2023, 6, 12),
        ),
        # 4 ноября
        WorkWeekend(
            row_id=7,
            name="4 ноября",
            date_begin=datetime.datetime(2023, 11, 4),
            date_finish=datetime.datetime(2023, 11, 4),
        ),
        # Повторяющиеся выходные (каждое воскресенье)
        WorkWeekend(
            row_id=8,
            name="Воскресенье",
            date_begin=datetime.datetime(2023, 1, 1),
            date_finish=datetime.datetime(2023, 1, 1),
            period_unit=WorkWeekendPeriodUnitTypes.DAY,
            period_value=7,
        ),
    ]

    return WorkScheduleCommon(
        row_id=1,
        name="Рабочий календарь с исключениями",
        work_weekends=work_weekends,
        work_week_schedule=WorkWeekSchedule(
            row_id=1,
            name="Пятидневная рабочая неделя с исключениями",
            work_days_schedule=work_days_schedule,
        ),
    )


def test_with_exceptions_cache():
    """Тест с исключениями и кэшированием"""
    
    gc.collect()
    
    operation_count = 1000
    start_datetime = datetime.datetime(year=2023, month=1, day=1)
    finish_datetime = datetime.datetime(year=2023, month=12, day=31)

    work_schedule = create_work_schedule_with_exceptions()
    cache = WorkHoursCache("exceptions_test_cache.pkl")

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
    
    print(f"С кэшем и исключениями: {total_work_seconds / 60 / 60:.0f} часов, {execution_time:.3f} сек")
    
    return execution_time


def test_with_exceptions_no_cache():
    """Тест с исключениями БЕЗ кэширования"""
    
    gc.collect()
    
    operation_count = 1000  # Уменьшаем для теста с исключениями
    start_datetime = datetime.datetime(year=2023, month=1, day=1)
    finish_datetime = datetime.datetime(year=2023, month=12, day=31)

    work_schedule = create_work_schedule_with_exceptions()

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
    
    print(f"Без кэша с исключениями: {total_work_seconds / 60 / 60:.0f} часов, {execution_time:.3f} сек")
    
    return execution_time


def main():
    print("ТЕСТ С ИСКЛЮЧЕНИЯМИ: КЭШ VS БЕЗ КЭША")

    
    cache_time = test_with_exceptions_cache()
    no_cache_time = test_with_exceptions_no_cache()
    
    print(f"Ускорение: {no_cache_time/cache_time:.1f}x")
    
    if os.path.exists("exceptions_test_cache.pkl"):
        os.remove("exceptions_test_cache.pkl")


if __name__ == '__main__':
    main() 