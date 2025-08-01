import datetime
import time
import os
import gc
import sys
import psutil
import pickle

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


def get_memory_usage():
    """Получает текущее использование памяти процессом"""
    process = psutil.Process()
    return process.memory_info().rss / 1024 / 1024  # в МБ


def test_cache_memory_usage():
    """Тестирует использование памяти кэшем"""
    print("🧠 ТЕСТ ИСПОЛЬЗОВАНИЯ ПАМЯТИ КЭШЕМ")
    print("=" * 60)
    
    # Очищаем память
    gc.collect()
    initial_memory = get_memory_usage()
    print(f"Начальное использование памяти: {initial_memory:.2f} МБ")
    
    # Создаем расписание
    work_schedule = create_work_schedule()
    
    # Создаем кэш
    cache = WorkHoursCache("memory_test_cache.pkl")
    
    # Тестируем разные периоды
    test_periods = [
        (datetime.datetime(2023, 1, 1), datetime.datetime(2023, 1, 31)),  # 1 месяц
        (datetime.datetime(2023, 1, 1), datetime.datetime(2023, 12, 31)),  # 1 год
        (datetime.datetime(2023, 1, 1), datetime.datetime(2025, 12, 31)),  # 3 года
    ]
    
    for start_date, end_date in test_periods:
        print(f"\n📅 Тестируем период: {start_date.date()} - {end_date.date()}")
        
        # Очищаем кэш
        cache.clear_cache()
        gc.collect()
        memory_before = get_memory_usage()
        
        # Заполняем кэш
        current_date = start_date
        cache_entries = 0
        
        while current_date <= end_date:
            hours = cache.get_work_hours(work_schedule, current_date)
            if hours > 0:
                cache_entries += 1
            current_date += datetime.timedelta(days=1)
        
        memory_after = get_memory_usage()
        cache_size = cache.get_cache_size()
        file_size = cache.get_cache_file_size()
        
        print(f"  Записей в кэше: {cache_size}")
        print(f"  Размер файла: {file_size:.2f} КБ" if file_size else "  Размер файла: не создан")
        print(f"  Использование памяти: {memory_before:.2f} → {memory_after:.2f} МБ")
        print(f"  Прирост памяти: {memory_after - memory_before:.2f} МБ")
        
        # Сохраняем кэш
        cache.save_cache()
        
        # Проверяем размер файла после сохранения
        if os.path.exists("memory_test_cache.pkl"):
            file_size_after = os.path.getsize("memory_test_cache.pkl") / 1024
            print(f"  Размер файла после сохранения: {file_size_after:.2f} КБ")
    
    # Очищаем файл
    if os.path.exists("memory_test_cache.pkl"):
        os.remove("memory_test_cache.pkl")
    
    print(f"\n✅ Финальное использование памяти: {get_memory_usage():.2f} МБ")


def test_lru_cache_memory():
    """Тестирует использование памяти LRU кэшем"""
    print(f"\n🔄 ТЕСТ LRU КЭША")
    print("=" * 60)
    
    gc.collect()
    initial_memory = get_memory_usage()
    print(f"Начальное использование памяти: {initial_memory:.2f} МБ")
    
    work_schedule = create_work_schedule()
    cache = WorkHoursCache("lru_test_cache.pkl")
    
    # Тестируем превышение лимита кэша (1024 записи)
    test_date = datetime.datetime(2023, 1, 1)
    
    print("Заполняем кэш до лимита...")
    for i in range(1500):  # Больше чем maxsize=1024
        test_date = datetime.datetime(2023, 1, 1) + datetime.timedelta(days=i)
        cache.get_work_hours(work_schedule, test_date)
        
        if i % 100 == 0:
            memory_usage = get_memory_usage()
            print(f"  Записей: {i}, Память: {memory_usage:.2f} МБ")
    
    final_memory = get_memory_usage()
    print(f"Финальное использование памяти: {final_memory:.2f} МБ")
    print(f"Прирост памяти: {final_memory - initial_memory:.2f} МБ")
    
    # Очищаем
    if os.path.exists("lru_test_cache.pkl"):
        os.remove("lru_test_cache.pkl")


def main():
    test_cache_memory_usage()
    test_lru_cache_memory()


if __name__ == '__main__':
    main() 