import subprocess
import os

def test_golden_master():
    result = subprocess.run(["python3", "blocknot_old.py"], capture_output=True, text=True)
    current_output = result.stdout

    golden_file = "golden_output.txt"

    if not os.path.exists(golden_file):
        with open(golden_file, "w", encoding="utf-8") as f:
            f.write(current_output)
        print("[INFO] Створено новий еталон golden_output.txt")
        return

    with open(golden_file, "r", encoding="utf-8") as f:
        expected_output = f.read()

    assert current_output == expected_output, "ПОМИЛКА: Вивід програми змінився! Golden Master тест не пройдено."
    print("УСПІХ: Golden Master тест пройдено зеленим! Вивід ідентичний еталону.")

if __name__ == "__main__":
    test_golden_master()