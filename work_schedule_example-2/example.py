import datetime
import time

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
            # период работы с 8:00 до 12:00
            WorkPeriod(
                row_id=1,
                begin=datetime.time(hour=8),
                finish=datetime.time(hour=12),
                work_period_type=WorkPeriodTypes.WORK,
            ),
            # период обеда с 12:00 до 13:00
            WorkPeriod(
                row_id=2,
                begin=datetime.time(hour=12),
                finish=datetime.time(hour=13),
                work_period_type=WorkPeriodTypes.LUNCH,
            ),
            # период работы с 13:00 до 17:00
            WorkPeriod(
                row_id=3,
                begin=datetime.time(hour=13),
                finish=datetime.time(hour=17),
                work_period_type=WorkPeriodTypes.WORK,
            ),
        ],
    )


def example():

    operation_count = 10000
    start_datetime = datetime.datetime(year=2023, month=1, day=1)
    finish_datetime = datetime.datetime(year=2025, month=1, day=1)

    print(
        f"Расчет рабочих часов по {operation_count} операций в период "
        f"c {start_datetime.strftime('%d.%m.%Y')} по {finish_datetime.strftime('%d.%m.%Y')}"
    )

    work_week_days = (
        DaysOnWeek.MONDAY,
        DaysOnWeek.TUESDAY,
        DaysOnWeek.WEDNESDAY,
        DaysOnWeek.THURSDAY,
        DaysOnWeek.FRIDAY,
    )

    work_days_schedule = [get_day_schedule(day_on_week=day_on_week) for day_on_week in work_week_days]

    work_schedule = WorkScheduleCommon(
        row_id=1,
        name="Рабочий календарь с 08:00 до 17:00",
        work_weekends=[],
        work_week_schedule=WorkWeekSchedule(
            row_id=1,
            name="Пятидневная рабочая неделя для календаря c 08:00 до 17:00",
            work_days_schedule=work_days_schedule,
        ),
    )

    # считаем суммарное кол-во рабочих часов по календарю (в секундах)
    total_work_seconds = sum(
        sum(
            (period_finish - period_start).total_seconds()
            for period_start, period_finish in work_schedule.iterate_over_work_periods(
                start_datetime=start_datetime, finish_datetime=finish_datetime, period_type=WorkPeriodTypes.WORK, sorted_periods=True
            )
        )
        for i in range(operation_count)
    )

    print('Итого часов:', total_work_seconds / 60 / 60)


if __name__ == '__main__':
    start_time = time.time()
    example()
    print("--- %s seconds ---" % (time.time() - start_time))
