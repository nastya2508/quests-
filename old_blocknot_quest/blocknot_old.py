items_list = []

def load_data():
    
    items_list.append({"name": "Гаєчний ключ", "category": "інструменти", "quantity": 3, "value": 15.0, "condition": "уживаний"})
    items_list.append({"name": "Старий чайник", "category": "посуд", "quantity": 1, "value": 50.0, "condition": "зламаний"})

def print_report():
    load_data() 
    print("=== ЗВІТ СТАРОГО БЛОКНОТА ===")
    for item in items_list:
        
        if item["condition"] == "уживаний":
            coef = 0.7
        elif item["condition"] == "зламаний":
            coef = 0.3
        else:
            coef = 1.0
            
        total = item["quantity"] * item["value"] * coef
        print(f"[{item['category']}] {item['name']} ({item['quantity']} шт.) - {item['value']} грн/шт, стан: {item['condition']}, сума: {total}")

if __name__ == "__main__":
    print_report()