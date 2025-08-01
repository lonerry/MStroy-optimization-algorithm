from typing import List, Iterator, Tuple
import datetime

from work_schedule_lib import WorkSchedule, WorkWeekSchedule, WorkWeekend, WorkScheduleTypes


class WorkScheduleCommon(WorkSchedule):
    """Класс описания рабочего календаря"""

    _work_week_schedule: WorkWeekSchedule | None

    def __init__(
        self,
        row_id: int,
        name: str,
        work_weekends: List[WorkWeekend] | None = None,
        work_week_schedule: WorkWeekSchedule | None = None,
    ):
        self._work_week_schedule = work_week_schedule

        super().__init__(
            row_id=row_id,
            name=name,
            work_schedule_type=WorkScheduleTypes.COMMON,
            work_weekends=work_weekends,
        )

    @property
    def work_week_schedule(self) -> WorkWeekSchedule | None:
        """
        Свойство рабочего расписания недели

        Returns:
            WorkWeekSchedule | None: Рабочее расписание на неделю
        """
        return self._work_week_schedule

    @work_week_schedule.setter
    def work_week_schedule(self, val: WorkWeekSchedule | None) -> None:
        """
        Сеттер для рабочего расписания недели

        Args:
            val (WorkWeekSchedule): Объект рабочего расписания на неделю

        Returns:
            None
        """
        self._work_week_schedule = val

    def get_work_periods(self, begin_ts: datetime.datetime) -> list:
        """Метод получения рабочих периодов на текущий день"""
        from work_schedule_lib import WorkPeriodTypes
        
        if not self.work_week_schedule:
            return []
            
        # Получаем день недели
        day_name = begin_ts.strftime('%A').upper()
        
        # Ищем расписание для этого дня
        for work_day_schedule in self.work_week_schedule.work_days_schedule:
            if work_day_schedule.day_on_week.value.upper() == day_name:
                return work_day_schedule.periods or []
        
        return []
