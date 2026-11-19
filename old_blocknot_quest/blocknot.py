from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
import csv

class Condition(Enum):
    NEW = "новий"
    USED = "уживаний"
    BROKEN = "зламаний"

CONDITION_COEFFICIENTS = {
    Condition.NEW: 1.0,
    Condition.USED: 0.7,
    Condition.BROKEN: 0.3
}

@dataclass(order=True)
class Item:
    category: str
    value: float
    name: str = field(compare=False)
    quantity: int = field(compare=False)
    condition: Condition = field(compare=False)
    location: str = field(compare=False)
    date_added: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d"), compare=False)

    def total_value(self) -> float:
        coef = CONDITION_COEFFICIENTS.get(self.condition, 1.0)
        return self.quantity * self.value * coef

    def __str__(self) -> str:
        return f"[{self.category}] {self.name} ({self.quantity} шт.) - {self.value} грн/шт, стан: {self.condition.value}"

@dataclass
class Inventory:
    items: list[Item] = field(default_factory=list)

    def add_item(self, item: Item):
        if any(existing.name == item.name for existing in self.items):
            raise ValueError(f"Предмет з назвою '{item.name}' вже існує на складі!")
        self.items.append(item)

    def remove_item(self, name: str):
        self.items = [item for item in self.items if item.name != name]

    def find_by_category(self, category: str) -> list[Item]:
        return [item for item in self.items if item.category == category]

    def total_inventory_value(self) -> float:
        return sum(item.total_value() for item in self.items)

    def filter_items(self, **kwargs) -> list[Item]:
        """Універсальна фільтрація за будь-якими полями"""
        result = self.items
        for key, value in kwargs.items():
            result = [item for item in result if getattr(item, key, None) == value]
        return result

    def sort_items(self):
        """Сортування за категорією, а потім за ціною"""
        self.items.sort()

    def export_summary(self) -> dict:
        """Повертає кількість предметів по категоріях"""
        summary = {}
        for item in self.items:
            summary[item.category] = summary.get(item.category, 0) + item.quantity
        return summary

    def save_to_csv(self, file_path: str):
        with open(file_path, mode='w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['name', 'category', 'quantity', 'value', 'condition', 'location', 'date_added'])
            for item in self.items:
                writer.writerow([
                    item.name, item.category, item.quantity, item.value, 
                    item.condition.value, item.location, item.date_added
                ])

def load_from_csv(file_path: str) -> Inventory:
    """Завантажує дані та повертає ізольований об'єкт Inventory без глобального стану"""
    inventory = Inventory()
    with open(file_path, mode='r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            cond_map = {"новий": Condition.NEW, "уживаний": Condition.USED, "зламаний": Condition.BROKEN}
            condition = cond_map.get(row.get('condition', 'новий'), Condition.NEW)
            
            item = Item(
                name=row['name'],
                category=row['category'],
                quantity=int(row['quantity']),
                value=float(row['value']),
                condition=condition,
                location=row['location'],
                date_added=row.get('date_added', datetime.now().strftime("%Y-%m-%d"))
            )
            try:
                inventory.add_item(item)
            except ValueError:
                pass 
    return inventory