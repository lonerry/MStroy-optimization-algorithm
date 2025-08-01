import datetime
import time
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


def get_day_schedule(day_on_week: DaysOnWeek) -> WorkDaySchedule:
    return WorkDaySchedule(
        row_id=1,
        name="День рабочей недели",
        shift=ShiftTypes.DAY,
        day_on_week=day_on_week,
        periods=[
            WorkPeriod(
                row_id=1,
                begin=datetime.time(hour=9),
                finish=datetime.time(hour=12),
                work_period_type=WorkPeriodTypes.WORK,
            ),
            WorkPeriod(
                row_id=2,
                begin=datetime.time(hour=13),
                finish=datetime.time(hour=18),
                work_period_type=WorkPeriodTypes.WORK,
            ),
        ],
    )


def create_schedule_1():
    """Создает расписание 1: 09:00-12:00, 13:00-18:00"""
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
        name="Расписание 1",
        work_weekends=[],
        work_week_schedule=WorkWeekSchedule(
            row_id=1,
            name="Пятидневка 1",
            work_days_schedule=work_days_schedule,
        ),
    )


def create_schedule_2():
    """Создает расписание 2: 10:00-14:00, 15:00-19:00"""
    work_week_days = (
        DaysOnWeek.MONDAY,
        DaysOnWeek.TUESDAY,
        DaysOnWeek.WEDNESDAY,
        DaysOnWeek.THURSDAY,
        DaysOnWeek.FRIDAY,
    )

    work_days_schedule = []
    for day_on_week in work_week_days:
        work_days_schedule.append(WorkDaySchedule(
            row_id=1,
            name="День рабочей недели",
            shift=ShiftTypes.DAY,
            day_on_week=day_on_week,
            periods=[
                WorkPeriod(
                    row_id=1,
                    begin=datetime.time(hour=10),
                    finish=datetime.time(hour=14),
                    work_period_type=WorkPeriodTypes.WORK,
                ),
                WorkPeriod(
                    row_id=2,
                    begin=datetime.time(hour=15),
                    finish=datetime.time(hour=19),
                    work_period_type=WorkPeriodTypes.WORK,
                ),
            ],
        ))

    return WorkScheduleCommon(
        row_id=2,
        name="Расписание 2",
        work_weekends=[],
        work_week_schedule=WorkWeekSchedule(
            row_id=2,
            name="Пятидневка 2",
            work_days_schedule=work_days_schedule,
        ),
    )


def get_periods_intersection_old(first, second):
    """Старый алгоритм пересечений с вложенными циклами O(nm)"""
    res = []
    for first_period in first:
        for second_period in second:
            begin = max(first_period[0], second_period[0])
            end = min(first_period[1], second_period[1])
            if begin < end:
                res.append((begin, end))
    return res


def get_periods_intersection_new(first, second):
    """Новый алгоритм пересечений с сортировкой O(n log n)"""
    if not first or not second:
        return []
    
    # Сортируем периоды по времени начала
    first_sorted = sorted(first, key=lambda x: x[0])
    second_sorted = sorted(second, key=lambda x: x[0])
    
    res = []
    i, j = 0, 0
    
    while i < len(first_sorted) and j < len(second_sorted):
        first_start, first_end = first_sorted[i]
        second_start, second_end = second_sorted[j]
        
        if first_end <= second_start:
            i += 1
        elif second_end <= first_start:
            j += 1
        else:
            # Есть пересечение -> двигаемся дальше и добавляем пересечение в список
            intersection_start = max(first_start, second_start)
            intersection_end = min(first_end, second_end)
            
            if intersection_start < intersection_end:
                res.append((intersection_start, intersection_end))
            
            # Переходим к следующему периоду
            if first_end < second_end:
                i += 1
            elif second_end < first_end:
                j += 1
            else:
                i += 1
                j += 1
    
    return res


def main():
    # Создаем расписания
    schedule_1 = create_schedule_1()
    schedule_2 = create_schedule_2()
    
    start_datetime = datetime.datetime(2023, 1, 1)
    finish_datetime = datetime.datetime(2023, 1, 7)
    
    # Получаем периоды из расписаний
    periods_1 = list(schedule_1.iterate_over_work_periods(
        start_datetime=start_datetime,
        finish_datetime=finish_datetime,
        period_type=WorkPeriodTypes.WORK,
        sorted_periods=True
    ))
    
    periods_2 = list(schedule_2.iterate_over_work_periods(
        start_datetime=start_datetime,
        finish_datetime=finish_datetime,
        period_type=WorkPeriodTypes.WORK,
        sorted_periods=True
    ))
    
    periods_1_short = periods_1[:2]
    periods_2_short = periods_2[:2]
    
    multipliers = [100, 500, 1000, 2000, 5000]
    
    print(f"{'Множитель':<12} {'Периодов':<12} {'Старый (сек)':<15} {'Новый (сек)':<15}")
    print("-" * 60)
    
    for multiplier in multipliers:
        periods_1_multiplied = periods_1_short * multiplier
        periods_2_multiplied = periods_2_short * multiplier
        
        total_periods = len(periods_1_multiplied) + len(periods_2_multiplied)
        
        # Тестируем старый алгоритм
        start_time = time.time()
        intersections_old = get_periods_intersection_old(periods_1_multiplied, periods_2_multiplied)
        old_time = time.time() - start_time
        
        # Тестируем новый алгоритм
        start_time = time.time()
        intersections_new = get_periods_intersection_new(periods_1_multiplied, periods_2_multiplied)
        new_time = time.time() - start_time
        
        print(f"{multiplier:<12} {total_periods:<12} {old_time:<15.3f} {new_time:<15.3f}")


if __name__ == '__main__':
    main() 