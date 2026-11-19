from blocknot import load_from_csv

inventory = load_from_csv("barakhlo.csv")

print("=== ЗАГАЛЬНА ВАРТІСТЬ СКЛАДУ ===")
print(f"{inventory.total_inventory_value()} грн\n")

print("=== УСІ ПРЕДМЕТИ ===")
for item in inventory.items:
    print(item)