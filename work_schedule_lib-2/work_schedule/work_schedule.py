"""Модуль базовых классов календарей"""

import json
from datetime import date, datetime, time, timedelta
from functools import reduce
from typing import Dict, Iterable, Iterator, List, Self, Tuple, Union

from ..utils import apply_offset_to_datetime, check_date_between_two_dates
from ..work_day_schedule import WorkDaySchedule
from ..work_period import Period, WorkPeriod, WorkPeriodTypes
from ..work_week_schedule import WorkWeekSchedule
from ..work_weekend import WorkWeekend, WorkWeekendPeriodUnitTypes
from .work_schedule_constant import (
    FORMAT_WEEKDAY_NAME,
    MAX_FINISH_DATE,
    MAX_FINISH_DATE_REVERSE,
    MIN_TIME,
    SECONDS_IN_HOUR,
)
from .work_schedule_types import WorkScheduleTypes




class WorkSchedule:
    """Базовый класс календаря"""

    _row_id: int
    _name: str
    _work_schedule_type: WorkScheduleTypes
    _cut_time_before: bool
    _work_weekends: List[WorkWeekend] | None
    _using_in_month_table: bool

    def __init__(
        self,
        row_id: int,
        name: str,
        work_schedule_type: WorkScheduleTypes,
        cut_time_before: bool | None = True,
        work_weekends: List[WorkWeekend] | None = None,
        using_in_month_table: bool | None = False,
    ):
        self._row_id = row_id
        self._name = name
        self._work_schedule_type = work_schedule_type
        self._cut_time_before = cut_time_before
        self._work_weekends = work_weekends or []
        self._using_in_month_table = using_in_month_table
        self._total_hours_by_day: Dict[str, float] = {}
        
        # Кэшируем исключения при инициализации для быстрого доступа
        self._weekend_cache = self._build_weekend_cache()
        self._adjusted_weekend_cache = {}

    def _build_weekend_cache(self) -> Dict[date, WorkWeekend]:
        """
        Создает кэш исключений для быстрого поиска O(1)
        
        Returns:
            Dict[date, WorkWeekend]: Словарь дата -> исключение
        """
        cache = {}
        if not self._work_weekends:
            return cache
            
        for weekend in self._work_weekends:
            # Генерируем все возможные даты для этого исключения
            for date in self._generate_weekend_dates(weekend):
                cache[date] = weekend
        return cache
    
    def _generate_weekend_dates(self, weekend: WorkWeekend) -> Iterator[date]:
        """
        Генерирует все даты, на которые действует исключение
        
        Args:
            weekend (WorkWeekend): Исключение
            
        Yields:
            date: Дата исключения
        """
        if not weekend.period_unit or not weekend.period_value:
            # Простое исключение без повторений
            current_date = weekend.date_begin
            end_date = weekend.date_finish
            while current_date <= end_date:
                yield current_date
                current_date += timedelta(days=1)
            return
            
        # Исключение с повторениями
        start_date = weekend.date_begin
        end_date = weekend.date_finish
        
        # Генерируем даты на несколько лет вперед
        for year in range(start_date.year - 1, start_date.year + 3):
            for month in range(1, 13):
                for day in range(1, 32):
                    try:
                        test_date = date(year, month, day)
                        # Проверяем, попадает ли дата в исключение
                        adjusted_begin, adjusted_end = self.change_work_weekend_dates_by_period_unit(
                            weekend, test_date
                        )
                        if adjusted_begin.date() <= test_date <= adjusted_end.date():
                            yield test_date
                    except ValueError:
                        # Некорректная дата (например, 30 февраля)
                        continue

    def get_work_weekend_on_date_cached(self, on_date: date) -> WorkWeekend | None:
        """
        Оптимизированный метод получения исключения по дате O(1)
        
        Args:
            on_date (date): Дата для поиска
            
        Returns:
            WorkWeekend | None: Исключение или None
        """
        return self._weekend_cache.get(on_date, None)
    
    def get_adjusted_weekend_cached(self, weekend: WorkWeekend, on_date: date) -> Tuple[datetime, datetime]:
        """
        Кэшированный метод получения скорректированных дат исключения
        
        Args:
            weekend (WorkWeekend): Исключение
            on_date (date): Дата
            
        Returns:
            Tuple[datetime, datetime]: Скорректированные даты
        """
        cache_key = (weekend.row_id, on_date)
        if cache_key not in self._adjusted_weekend_cache:
            self._adjusted_weekend_cache[cache_key] = self.change_work_weekend_dates_by_period_unit(
                weekend, on_date
            )
        return self._adjusted_weekend_cache[cache_key]

    def to_dict(self) -> dict:
        """
        Метод для преобразования класса календаря в словарь

        Returns:
            dict: Словарь вида имя поля календаря: значение
        """
        return {
            "name": self._name,
            "work_schedule_type": self._work_schedule_type,
            "cut_time_before": self._cut_time_before,
            "work_weekends": self._work_weekends,
        }

    @property
    def row_id(self) -> int:
        """
        Свойство идентификатора базового календаря

        Returns:
             int: Идентификатор базового календаря
        """
        return self._row_id

    @property
    def name(self) -> str:
        """
        Метод получения свойства имени календаря

        Returns:
            str: Имя календаря
        """
        return self._name

    @property
    def work_schedule_type(self) -> WorkScheduleTypes:
        """
        Метод получения свойства типа календаря

        Returns:
            WorkScheduleTypes: Тип календаря
        """
        return self._work_schedule_type

    @property
    def work_weekends(self) -> List[WorkWeekend] | None:
        """
        Метод получения свойства списка дней-исключений календаря

        Returns:
            List[WorkWeekend] | None: Список дней-исключений календаря
        """
        return self._work_weekends

    @work_weekends.setter
    def work_weekends(self, work_weekends: List[WorkWeekend]) -> None:
        """
        Сеттер календарных исключений для календаря. Используется при парсинге графика SP

        Args:
            work_weekends (List[WorkWeekend]): Список календарных исключений

        Returns:
            None
        """
        self._work_weekends = work_weekends

    @property
    def cut_time_before(self) -> bool:
        """
        Метод получения значения свойства cut_time_before

        Returns:
            bool: Флаг cut_time_before
        """
        return self._cut_time_before

    @property
    def work_week_schedule(self) -> WorkWeekSchedule | None:
        """
        Метод получения значения свойства work_week_schedule

        Returns:
            WorkWeekSchedule | None: Расписание на неделю
        """
        return None

    @property
    def work_days_schedule(self) -> Iterable[WorkDaySchedule] | None:
        """
        Свойство итерируемого объекта дневных расписаний с кэшированием

        Returns:
            Iterable[WorkDaySchedule] | None: Итерируемый объект дневных расписаний
        """
        if not hasattr(self, "_cached_work_days"):
            # Вычисляем один раз
            if self.work_week_schedule is not None:
                self._cached_work_days = self.work_week_schedule.work_days_schedule
            else:
                self._cached_work_days = None
        return self._cached_work_days

    @property
    def using_in_month_table(self) -> bool:
        """
        Свойство отображения календаря в табеле. Если календарь отображается в табеле, то он
        не отображается в графике и наоборот

        Returns:
            bool: Флаг отображения календаря в табеле
        """
        return self._using_in_month_table

    @property
    def total_hours_by_day(self) -> Dict[str, float]:
        """
        Свойство общих рабочих часов по дню недели

        Returns:
            Dict[str, float]: Словарь вида - наименование дня недели: общее количество рабочих часов
        """
        return self._total_hours_by_day

    def __eq__(self, rho: Self) -> bool:
        return (
            self._name == rho._name
            and self._work_schedule_type == rho._work_schedule_type
            and self._cut_time_before == rho._cut_time_before
        )

    def __ne__(self, rho: Self):
        return not self == rho

    def __hash__(self):
        return hash(self.row_id)

    def get_schedule_weekend_on_date(self, on_date: datetime) -> Union[WorkWeekend, None]:
        """Получить календарное исключение на день

        Args:
            on_date (datetime): Дата, на которую нужно найти исключение

        Returns:
            Union[WorkWeekend, None]: Календарное исключение
        """
        if not self.work_weekends:
            return None
        for weekend in self.work_weekends:
            if check_date_between_two_dates(on_date, weekend.date_begin, weekend.date_finish):
                return weekend
        return None

    @staticmethod
    def change_work_weekend_dates_by_period_unit(
        work_weekend: WorkWeekend, on_date: date
    ) -> Tuple[datetime, datetime]:
        """
        Вспомогательный метод изменения даты календарного исключения с учетом периода повторений для текущей
        даты

        Args:
            work_weekend (WorkWeekend): Календарное исключение
            on_date (date): Текущая дата, для которой необходимо изменить дату календарного исключения

        Returns:
            Tuple[datetime, datetime]: Измененные даты календарного исключения с учетом периода повторений
        """
        weekend_begin_date = work_weekend.date_begin
        weekend_finish_date = work_weekend.date_finish

        if work_weekend.period_unit and work_weekend.period_value:
            weekend_begin_date_year = on_date.year
            weekend_finish_date_year = on_date.year

            # Если календарное исключение с переходящим годом
            if weekend_begin_date.year != weekend_finish_date.year:
                if (
                    weekend_begin_date.replace(year=on_date.year - 1).date()
                    <= on_date
                    <= weekend_finish_date.replace(year=on_date.year).date()
                ):
                    weekend_begin_date_year -= 1
                elif (
                    weekend_begin_date.replace(year=on_date.year).date()
                    <= on_date
                    <= weekend_finish_date.replace(year=on_date.year + 1).date()
                ):
                    weekend_finish_date_year += 1

            match work_weekend.period_unit:
                case WorkWeekendPeriodUnitTypes.YEAR:
                    weekend_begin_date = weekend_begin_date.replace(year=weekend_begin_date_year)
                    weekend_finish_date = weekend_finish_date.replace(year=weekend_finish_date_year)
                case WorkWeekendPeriodUnitTypes.MONTH:
                    weekend_begin_date_month = on_date.month
                    weekend_finish_date_month = on_date.month

                    # Если календарное исключение с переходящим месяцем
                    if weekend_begin_date.month != weekend_finish_date.month:
                        if (
                            weekend_begin_date.replace(
                                year=(
                                    weekend_begin_date_year - 1
                                    if on_date.month == 1
                                    else weekend_begin_date_year
                                ),
                                month=on_date.month - 1 if on_date.month != 1 else 12,
                            ).date()
                            <= on_date
                            <= weekend_finish_date.replace(
                                year=weekend_finish_date_year, month=on_date.month
                            ).date()
                        ):
                            weekend_begin_date_year = (
                                weekend_begin_date_year - 1
                                if on_date.month == 1
                                else weekend_begin_date_year
                            )
                            weekend_begin_date_month = (
                                weekend_begin_date_month - 1 if on_date.month != 1 else 12
                            )

                        elif (
                            weekend_begin_date.replace(
                                year=weekend_begin_date_year, month=on_date.month
                            ).date()
                            <= on_date
                            <= weekend_finish_date.replace(
                                year=(
                                    weekend_finish_date_year + 1
                                    if on_date.month == 12
                                    else weekend_finish_date_year
                                ),
                                month=on_date.month + 1 if on_date.month != 12 else 1,
                            ).date()
                        ):
                            weekend_finish_date_year = (
                                weekend_finish_date_year + 1
                                if on_date.month == 12
                                else weekend_finish_date_year
                            )
                            weekend_finish_date_month = (
                                weekend_finish_date_month + 1 if on_date.month != 12 else 1
                            )

                    weekend_begin_date = weekend_begin_date.replace(
                        year=weekend_begin_date_year, month=weekend_begin_date_month
                    )
                    weekend_finish_date = weekend_finish_date.replace(
                        year=weekend_finish_date_year, month=weekend_finish_date_month
                    )
                case WorkWeekendPeriodUnitTypes.DAY:
                    weekend_begin_date = weekend_begin_date.replace(
                        year=weekend_begin_date_year,
                        month=on_date.month,
                        day=on_date.day,
                    )
                    weekend_finish_date = weekend_finish_date.replace(
                        year=weekend_finish_date_year,
                        month=on_date.month,
                        day=on_date.day,
                    )

        return weekend_begin_date, weekend_finish_date

    def get_work_weekend_on_date_with_period_unit(self, on_date: date) -> WorkWeekend | None:
        """
        Метод получения календарного исключения на день с учетом периода повторений

        Args:
            on_date (date): Дата, на которую нужно найти исключение

        Returns:
            WorkWeekend | None: Календарное исключение
        """
        work_weekend: WorkWeekend | None = None
        if not self.work_weekends:
            return None

        for weekend in self.work_weekends:
            weekend_begin_datetime, weekend_finish_datetime = self.change_work_weekend_dates_by_period_unit(
                work_weekend=weekend, on_date=on_date
            )

            if weekend_begin_datetime.date() <= on_date <= weekend_finish_datetime.date():
                work_weekend = weekend
                break

        return work_weekend



    def get_work_periods(self, begin_ts: datetime) -> list[WorkPeriod]:
        """Метод получения рабочих периодов на текущий день

        Returns:
            list[WorkPeriod]: Список периодов
        """
        return []

    def check_started_work_shift(
        self,
        last_date_start: datetime,
        tz_offset: int | None = None,
        mark_datetime: datetime | None = None,
    ) -> bool:
        """Метод для проверки уже открытой смены

        Args:
            last_date_start (datetime): Время предыдущей отметки о начале дня
            tz_offset (int | None): Смещение часового пояса. Defaults to None.
            mark_datetime (datetime | None): Время проверяемой отметки. Defaults to None.

        Returns:
            bool: True - есть открытая смена, False - открытой смены нет
        """
        if tz_offset is not None:
            last_date_start = apply_offset_to_datetime(last_date_start, tz_offset)

        time_delta = datetime.now()
        periods = self.get_work_periods(last_date_start)
        start = datetime(
            last_date_start.year,
            last_date_start.month,
            last_date_start.day,
            periods[0].begin.hour,
            periods[0].begin.minute,
        )
        finish = datetime(
            last_date_start.year,
            last_date_start.month,
            last_date_start.day,
            periods[-1].finish.hour,
            periods[-1].finish.minute,
        )
        finish = finish + timedelta(days=1 if periods[0].begin > periods[-1].begin else 0)
        end_day_of_start = datetime(
            year=start.year,
            month=start.month,
            day=start.day,
            hour=0,
            minute=0,
            second=0,
        ) + timedelta(days=1)
        # Либо отметка входит в рабочие промежутки
        # (проверка на тот случай, если смена перетекает в другой день)
        # Либо отметка в тот же день, что и начало смены
        # (такое может быть, если отметится до начала смены)
        if mark_datetime:
            if tz_offset:
                mark_datetime = apply_offset_to_datetime(mark_datetime, tz_offset)
            return (
                (start < mark_datetime < finish)
                or (last_date_start < start and last_date_start < mark_datetime < finish)
                or (mark_datetime < end_day_of_start)
            )
        return (start < time_delta < finish) or (time_delta.date() == start.date())

    def get_work_hours_from_period(self, date_time: datetime) -> float:
        """
        Метод получения рабочих часов периодов календаря с кэшированием

        Args:
            date_time (datetime): Дата на которую нужно получить часы

        Returns:
            float: Количество часов
        """
        # Используем кэшированную версию
        return self._get_work_hours_from_period_cached(date_time)
    
    def _get_work_hours_from_period_cached(self, date_time: datetime) -> float:
        """
        Кэшированная версия метода получения рабочих часов
        """
        from functools import lru_cache
        
        # Создаем кэшированную функцию для каждого экземпляра
        if not hasattr(self, '_cached_work_hours_func'):
            @lru_cache(maxsize=1024)
            def cached_func(date_key: str) -> float:
                # Преобразуем строку обратно в datetime
                dt = datetime.fromisoformat(date_key)
                return self._calculate_work_hours(dt)
            
            self._cached_work_hours_func = cached_func
        
        # Используем строковое представление даты как ключ кэша
        date_key = date_time.isoformat()
        return self._cached_work_hours_func(date_key)
    
    def _calculate_work_hours(self, date_time: datetime) -> float:
        """
        Внутренний метод для вычисления рабочих часов
        """
        seconds = 0.0

        if not (periods := self.get_work_periods(date_time)):
            return seconds

        for period in periods:
            if period.work_period_type == WorkPeriodTypes.WORK:
                p_start = datetime.combine(date_time.date(), period.begin)
                p_finish = datetime.combine(date_time.date(), period.finish)
                if p_start > p_finish:
                    p_finish = p_finish + timedelta(1)
                seconds += (p_finish - p_start).seconds

        return seconds / SECONDS_IN_HOUR

    def iterate_over_work_periods(
        self,
        start_datetime: datetime,
        finish_datetime: datetime | None = None,
        for_date: date | None = None,
        period_type: WorkPeriodTypes = WorkPeriodTypes.WORK,
        sorted_periods: bool = False,
        reverse_sorted_periods: bool = False,
    ) -> Iterator[Tuple[datetime, datetime]]:
        """
        Метод позволяющий перебирать последовательность рабочих периодов из заданного временного диапазона.

        Args:
            start_datetime (datetime): Время начала периода
            finish_datetime (finish_datetime: datetime | None): Время окончания периода. Defaults to None
            for_date (date | None): Вернуть периоды только на эту дату. Defaults to None
            period_type (WorkPeriodTypes): Вернуть периоды данного типа. Defaults to WorkPeriodTypes.WORK.
            sorted_periods (bool): Флаг сортировки периодов по времени начала. Defaults to False
            reverse_sorted_periods (bool): Флаг обратной сортировки периодов по времени начала.
                Defaults to False

        Returns:
            Iterator[Tuple[datetime, datetime]]: Генератор пар время начала рабочего периода, время
                окончания рабочего периода
        """
        start_date = start_datetime.date()
        finish_date = finish_datetime.date() if finish_datetime else MAX_FINISH_DATE
        finish_time = finish_datetime.time() if finish_datetime else time(23, 59, 59)
        finish_datetime = datetime.combine(finish_date, finish_time)

        work_days_schedule = (
            (self.work_week_schedule and self.work_week_schedule.work_days_schedule)
            or self.work_days_schedule
            or []
        )

        if for_date:
            if for_date < start_date or for_date > finish_date:
                return

            current_date = for_date
            end_date = for_date
        else:
            current_date = start_date
            end_date = finish_date



        def get_period_time_range(
            period: Period,
            current_work_weekend: WorkWeekend | None = None,
        ) -> [Tuple[datetime, datetime]]:
            """
            Вспомогательная функция для получения времени начала и окончания рабочего периода с учетом
            границ заданного временного промежутка

            Args:
                period (Period): Период работы по календарю
                current_work_weekend (WorkWeekend | None): Календарное исключение. Defaults to None

            Returns:
                Iterator[Tuple[datetime, datetime]]: Генератор пар время начала рабочего периода, время
                    окончания рабочего периода
            """
            period_start = datetime.combine(current_date, period.begin)
            period_finish = datetime.combine(
                (current_date + timedelta(days=1) if period.finish == MIN_TIME else current_date),
                period.finish,
            )
            first_period_start = max(period_start, start_datetime)
            first_period_finish = min(period_finish, finish_datetime)

            if first_period_start >= first_period_finish:
                return

            # Если есть календарное исключение (кэшированное)
            if current_work_weekend:
                work_weekend_start_datetime, work_weekend_finish_datetime = (
                    self.get_adjusted_weekend_cached(
                        weekend=current_work_weekend, on_date=current_date
                    )
                )

                # Список начал и окончания периодов исключения (для алгоритма заметания), ограниченные датам
                # начала и окончания периода операции
                all_work_weekend_periods: List[Tuple[datetime, int]] = []

                # Если у календарного исключения есть периоды, то дополнительно нужно учитывать их влияние
                if weekend_work_periods := list(
                    filter(
                        lambda wp: wp.work_period_type == period_type,
                        current_work_weekend.periods or [],
                    )
                ):
                    for current_weekend_period in weekend_work_periods:
                        weekend_period_start = max(
                            datetime.combine(current_date, current_weekend_period.begin),
                            work_weekend_start_datetime,
                            first_period_start,
                        )
                        weekend_period_finish = min(
                            datetime.combine(
                                (
                                    current_date + timedelta(days=1)
                                    if current_weekend_period.finish == MIN_TIME
                                    else current_date
                                ),
                                current_weekend_period.finish,
                            ),
                            work_weekend_finish_datetime,
                            first_period_finish,
                        )

                        if weekend_period_start < weekend_period_finish:
                            all_work_weekend_periods.extend(
                                ((weekend_period_start, -1), (weekend_period_finish, 1))
                            )

                # Иначе в качестве периода исключения берется начало и окончание всего календарного
                # исключения, с учетом текущего рабочего периода
                else:
                    weekend_period_start = max(work_weekend_start_datetime, first_period_start)
                    weekend_period_finish = min(work_weekend_finish_datetime, first_period_finish)

                    if weekend_period_start < weekend_period_finish:
                        all_work_weekend_periods.extend(
                            ((weekend_period_start, -1), (weekend_period_finish, 1))
                        )

                # Если в рамках рабочего периода есть периоды исключений, формируем список периодов методом
                # заметания. Список как стек вида - [начало, окончание, начало, окончание ...]
                if all_work_weekend_periods:
                    counter = 0
                    len_of_periods = len(all_work_weekend_periods)
                    list_periods: List[datetime] = []

                    for index, (current_datetime, border) in enumerate(
                        sorted(
                            all_work_weekend_periods,
                            key=lambda period_border: period_border[0],
                        ),
                        1,
                    ):
                        counter += border

                        if index == 1:
                            if current_datetime > first_period_start:
                                list_periods.append(first_period_start)
                                list_periods.append(current_datetime)
                            continue

                        if index == len_of_periods:
                            if current_datetime < first_period_finish:
                                list_periods.append(current_datetime)
                                list_periods.append(first_period_finish)
                            continue

                        if counter == 0:
                            list_periods.append(current_datetime)

                        if counter == -1:
                            list_periods.append(current_datetime)

                    for period_start, period_finish in [
                        list_periods[index : index + 2] for index in range(0, len(list_periods), 2)
                    ]:
                        if period_start < period_finish:
                            yield period_start, period_finish

                else:
                    yield first_period_start, first_period_finish
            else:
                                yield first_period_start, first_period_finish

        while current_date <= end_date:
            # Календарное исключение с учетом периода повторений (кэшированное)
            work_weekend = self.get_work_weekend_on_date_cached(on_date=current_date)

            # Обычный рабочий день
            day_on_week_name = current_date.strftime(FORMAT_WEEKDAY_NAME).upper()
            for work_day_schedule in work_days_schedule:
                if work_day_schedule.day_on_week.value.upper() == day_on_week_name:
                    workday_work_periods = filter(
                        lambda wp: wp.work_period_type == period_type,
                        work_day_schedule.periods or [],
                    )

                    if sorted_periods:
                        workday_work_periods = sorted(
                            workday_work_periods,
                            key=lambda wp: wp.begin,
                            reverse=reverse_sorted_periods,
                        )

                    for work_day_period in workday_work_periods:
                        for period_start, period_end in get_period_time_range(
                            period=work_day_period,
                            current_work_weekend=work_weekend,
                        ):
                            yield period_start, period_end

            current_date += timedelta(days=1)
        


    @staticmethod
    def iterate_over_work_period_intersections_general(
        work_schedules,
        start_datetime,
        finish_datetime=None,
        sorted_periods=False,
        reverse=False,
    ):
        """
        Универсальный метод для перебора пересечений рабочих периодов между несколькими графиками.
        reverse=False — вперёд, reverse=True — назад.
        """
        if not work_schedules:
            return

        if reverse:
            finish_datetime = finish_datetime or MAX_FINISH_DATE_REVERSE
            end_date = finish_datetime.date()
            current_date = start_datetime.date()
            step = -1
            start_dt, finish_dt = finish_datetime, start_datetime
            while current_date >= end_date:
                work_schedule_work_periods = [
                    list(
                        work_schedule.iterate_over_work_periods(
                            start_datetime=finish_dt,
                            finish_datetime=start_dt,
                            for_date=current_date,
                            sorted_periods=sorted_periods,
                        )
                    )
                    for work_schedule in work_schedules
                ]
                if work_schedule_work_periods:
                    yield from reduce(
                        WorkSchedule.get_periods_intersection_linear,
                        work_schedule_work_periods[1:],
                        work_schedule_work_periods[0],
                    )
                current_date += timedelta(days=step)
        else:
            end_date = finish_datetime.date() if finish_datetime else MAX_FINISH_DATE
            current_date = start_datetime.date()
            step = 1
            start_dt, finish_dt = start_datetime, finish_datetime
            while current_date <= end_date:
                work_schedule_work_periods = [
                    list(
                        work_schedule.iterate_over_work_periods(
                            start_datetime=start_dt,
                            finish_datetime=finish_dt,
                            for_date=current_date,
                            sorted_periods=sorted_periods,
                        )
                    )
                    for work_schedule in work_schedules
                ]
                if work_schedule_work_periods:
                    yield from reduce(
                        WorkSchedule.get_periods_intersection_linear,
                        work_schedule_work_periods[1:],
                        work_schedule_work_periods[0],
                    )
                current_date += timedelta(days=step)


    @staticmethod
    def get_periods_intersection(first, second):
        """
        Вспомогательный метод, возвращающий пересечения для двух списков периодов
        Использует оптимизированный алгоритм с сортировкой для O(n log n) сложности

        Args:
            first (List[Tuple[datetime, datetime]]): Список первых временных промежутков
            second (List[Tuple[datetime, datetime]]): Список вторых временных промежутков

        Returns:
            List[Tuple[datetime, datetime]]: Список пересечений временных промежутков
        """
        if not first or not second:
            return []
        
        # Сортируем периоды по времени начала для оптимизации
        first_sorted = sorted(first, key=lambda x: x[0])
        second_sorted = sorted(second, key=lambda x: x[0])
        
        res = []
        
        # Используем оптимизированный алгоритм с двумя указателями
        i, j = 0, 0
        
        while i < len(first_sorted) and j < len(second_sorted):
            first_start, first_end = first_sorted[i]
            second_start, second_end = second_sorted[j]
            
            # Проверяем, есть ли пересечение
            if first_end <= second_start:
                # Первый период полностью лежит перед вторым
                i += 1
            elif second_end <= first_start:
                # Второй период полностью лежит перед первым
                j += 1
            else:
                # Есть пересечение
                intersection_start = max(first_start, second_start)
                intersection_end = min(first_end, second_end)
                
                if intersection_start < intersection_end:
                    res.append((intersection_start, intersection_end))
                
                # Переходим к следующему периоду в том списке, который заканчивается раньше
                if first_end < second_end:
                    i += 1
                elif second_end < first_end:
                    j += 1
                else:
                    # Если периоды заканчиваются одновременно, переходим в обоих списках
                    i += 1
                    j += 1
        
        return res


