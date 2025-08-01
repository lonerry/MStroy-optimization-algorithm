# work-schedule-lib

Библиотека Python для работы с рабочими графиками и расписаниями.

## Требования

- Python >= 3.11
- pytz >= 2020.1

## Сборка

```bash
pip install .
```

## Использование в качестве библиотеки

```bash
pip install ../work_schedule_lib/
```

## Основные компоненты

- **WorkSchedule** - управление рабочими календарями
- **WorkWeekSchedule** - управление рабочими неделями
- **WorkDaySchedule** - управление рабочими расписаниями на день
- **WorkPeriod** - управление рабочими периодами  
- **WorkWeekend** - управление календарными исключениями
- **Utils** - вспомогательные функции для работы с датами


# Документация по улучшениям системы кэширования и производительности

## 📋 Обзор изменений - work_schedule_lib

В данном проекте были реализованы значительные улучшения системы кэширования рабочих периодов и оптимизация алгоритмов пересечения. Документация охватывает все внесенные изменения и их влияние на производительность.

## 🚀 Ключевые улучшения

### 1. Оптимизация алгоритмов пересечения периодов

#### Старый алгоритм (O(nm))
```python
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
```

#### Новый алгоритм (O(n log n)) (Не будет работать если внутри одного расписания есть пересечения)

```python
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
            # Есть пересечение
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
```

**Характеристики:**
- Сложность: O(n log n) - сортировка + линейный проход
- Значительно быстрее на больших объемах данных

### 2. Система кэширования рабочих часов

#### Кэширование на уровне дней
```python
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
```

**Особенности:**
- Кэширует общее количество часов за день
- Использует LRU (Least Recently Used) с лимитом 1024 записи
- Автоматическое удаление старых записей при превышении лимита

### 3. Принцип DRY в итераторах

#### Объединение методов итерации
Вместо дублирования кода для прямого и обратного прохода:

```python
# Старый подход (нарушение DRY)
def iterate_over_work_period_intersections(work_schedules, start_datetime, finish_datetime):
    # Код для прямого прохода

def iterate_over_work_period_intersections_reverse(work_schedules, start_datetime, finish_datetime):
    # Дублированный код для обратного прохода

# Новый подход (соблюдение DRY)
def iterate_over_work_period_intersections_general(work_schedules, start_datetime, 
                                                 finish_datetime=None, reverse=False):
    # Единая логика с параметром reverse
```

## 📁 Структура тестов

### Основные тестовые файлы

1. **`test_intersections.py`** - Тестирование алгоритмов пересечения
2. **`test_memory_usage.py`** - Анализ использования памяти
3. **`test_with_exceptions.py`** - Тестирование с исключениями
4. **`original_example_test.py`** - Сравнение с/без кэширования

### Запуск тестов
```bash
# Из корневой директории
cd tests
python test_intersections.py
python test_memory_usage.py
python test_with_exceptions.py
python original_example_test.py
```

