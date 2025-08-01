import datetime
import os
import pickle
from functools import lru_cache
from typing import Dict, Optional


class WorkHoursCache:
    """Класс для кэширования рабочих часов"""
    
    def __init__(self, cache_file: str = "work_hours_cache.pkl"):
        self.cache_file = cache_file
        self.cache: Dict[str, float] = {}
        self._load_cache()
    
    def _load_cache(self) -> None:
        """Загружает кэш из файла"""
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'rb') as f:
                    self.cache = pickle.load(f)
            except Exception as e:
                print(f"Ошибка загрузки кэша: {e}")
                self.cache = {}
        else:
            print("Кэш не найден, создаем новый")
    
    def save_cache(self) -> None:
        """Сохраняет кэш в файл"""
        try:
            with open(self.cache_file, 'wb') as f:
                pickle.dump(self.cache, f)
            print(f"Сохранено {len(self.cache)} записей в кэш")
        except Exception as e:
            print(f"Ошибка сохранения кэша: {e}")
    
    @lru_cache(maxsize=1024)
    def get_work_hours(self, work_schedule, date: datetime.datetime) -> float:
        """
        Получает рабочие часы для даты с кэшированием
        
        Args:
            work_schedule: Объект расписания
            date: Дата для расчета
            
        Returns:
            float: Количество рабочих часов
        """
        date_key = date.strftime('%Y-%m-%d')
        
        if date_key not in self.cache:
            # Вычисляем и кэшируем
            self.cache[date_key] = work_schedule.get_work_hours_from_period(date)
        
        return self.cache[date_key]
    
    @lru_cache(maxsize=1024)
    def calculate_total_hours(
        self, 
        work_schedule, 
        start_date: datetime.datetime, 
        end_date: datetime.datetime
    ) -> float:
        """
        Вычисляет общее количество рабочих часов за период
        
        Args:
            work_schedule: Объект расписания
            start_date: Начальная дата
            end_date: Конечная дата
            
        Returns:
            float: Общее количество рабочих часов
        """
        total_hours = 0.0
        current_date = start_date
        
        while current_date < end_date:
            hours = self.get_work_hours(work_schedule, current_date)
            if hours > 0:  # только рабочие дни
                total_hours += hours
            current_date += datetime.timedelta(days=1)
        
        return total_hours
    
    def get_cache_size(self) -> int:
        """Возвращает количество записей в кэше"""
        return len(self.cache)
    
    def get_cache_file_size(self) -> Optional[float]:
        """Возвращает размер кэш-файла в КБ"""
        if os.path.exists(self.cache_file):
            return os.path.getsize(self.cache_file) / 1024
        return None
    
    def clear_cache(self) -> None:
        """Очищает кэш"""
        self.cache = {}
        if os.path.exists(self.cache_file):
            os.remove(self.cache_file)
            print("Кэш очищен") 