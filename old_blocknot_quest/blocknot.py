import csv
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class Condition(Enum):
    NEW = "новий"
    USED = "уживаний"
    BROKEN = "зламаний"

    @classmethod
    def from_str(cls, label: str) -> "Condition":
        cleaned = label.strip().lower()
        for member in cls:
            if member.value == cleaned:
                return member
        raise ValueError(f"Невідомий стан предмета: {label}")


CONDITION_MULTIPLIERS: dict[Condition, float] = {
    Condition.NEW: 1.0,
    Condition.USED: 0.7,
    Condition.BROKEN: 0.2,
}


@dataclass(order=True)
class Item:
    category: str
    value: float
    name: str
    quantity: int
    condition: Condition
    location: str
    added_at: datetime = field(default_factory=datetime.now, compare=False)

    def total_value(self) -> float:
        return self.quantity * self.value * CONDITION_MULTIPLIERS[self.condition]

    def __str__(self) -> str:
        return (
            f"[{self.category}] {self.name} ({self.quantity} шт.) - "
            f"{self.value} грн/шт, стан: {self.condition.value}"
        )


@dataclass
class Inventory:
    items: list[Item] = field(default_factory=list)

    def add_item(self, item: Item) -> None:
        if any(existing.name == item.name for existing in self.items):
            raise ValueError(f"Предмет із назвою '{item.name}' вже існує на складі.")
        self.items.append(item)

    def remove_item(self, name: str) -> bool:
        for idx, item in enumerate(self.items):
            if item.name == name:
                del self.items[idx]
                return True
        return False

    def find_by_category(self, category: str) -> list[Item]:
        return [item for item in self.items if item.category == category]

    def total_inventory_value(self) -> float:
        return sum(item.total_value() for item in self.items)

    def filter_items(
        self, sort_by: str | None = None, reverse: bool = False, **criteria: Any
    ) -> list[Item]:
        result = self.items
        for attr, expected_val in criteria.items():
            if attr not in Item.__dataclass_fields__:
                raise AttributeError(f"Item не має поля '{attr}'")
            result = [item for item in result if getattr(item, attr) == expected_val]

        if sort_by is not None:
            result = sorted(result, key=lambda item: getattr(item, sort_by), reverse=reverse)
        return list(result)

    def export_summary(self) -> dict[str, int]:
        summary: dict[str, int] = {}
        for item in self.items:
            summary[item.category] = summary.get(item.category, 0) + item.quantity
        return summary

    def save_to_csv(self, filepath: str) -> None:
        with open(filepath, mode="w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file, delimiter=";")
            for item in self.items:
                writer.writerow([
                    item.name,
                    item.category,
                    item.quantity,
                    item.value,
                    item.condition.value,
                    item.location,
                ])


def load_from_csv(filepath: str) -> Inventory:
    inventory = Inventory()
    with open(filepath, mode="r", encoding="utf-8", newline="") as file:
        reader = csv.reader(file, delimiter=";")
        for row in reader:
            if not row:
                continue
            item = Item(
                name=row[0],
                category=row[1],
                quantity=int(row[2]),
                value=float(row[3]),
                condition=Condition.from_str(row[4]),
                location=row[5],
            )
            inventory.add_item(item)
    return inventory


def load(f: str) -> Inventory:
    return load_from_csv(f)


def zvit(f: str) -> None:
    inventory = load(f)
    vsoho = inventory.total_inventory_value()

    print("Барахла:", len(inventory.items))
    for item in sorted(inventory.items, key=lambda t: t.location):
        s = item.total_value()
        print(item.location, "|", item.name, "|", item.quantity, "шт |", round(s, 2))
    print("Разом:", round(vsoho, 2))


if __name__ == "__main__":
    zvit("barakhlo.csv")