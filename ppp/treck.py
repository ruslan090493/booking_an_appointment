from dataclasses import dataclass


@dataclass
class Expense:
    title: str
    category: str
    amount: float


def print_menu() -> None:
    print("\n====== Трекер расходов ======")
    print("1. Добавить расход")
    print("2. Показать все расходы")
    print("3. Показать общую сумму")
    print("4. Показать статистику по категориям")
    print("5. Удалить расход")
    print("6. Показать самый большой расход")
    print("7. Выход\n")
    
def show_all_expenses(expenses: list[Expense]) -> None:
    if not expenses:
        print('Расходы отсутствуют ')
        return
    print('Все расходы: ')
    for el in expenses:
        print(f'Название: {el.title}, Категория: {el.category}, Сумма расхода: {el.amount}')

def add_sum(expenses: list[Expense]) -> list[float]:
    all_sum = []
    for el in expenses:
        all_sum.append(el.amount)
    return all_sum

def show_all_sum(exp: list[float]) -> None:
    if not exp:
        print('Расходы отсутствуют, поэтому считать нечего')
        return
    print(f'Общая сумма расходов: {sum(exp)}')

def show_static_category(expenses: list) -> None:
    category = []
    count_category = {}
    if not expenses:
        print('Расходы отсутствуют, поэтому категории не посчитать')
        return
    for el in expenses:
        category.append(el.category)
    for i in category:
        if not i in count_category:
            count_category[i] = 1
        else:
            count_category[i] += 1
    for i, j in count_category.items():
        print(f'Категория - {i}, встречается {j} раз(а)')
    
def del_expenses(expenses) -> None:
    if not expenses:
        print('Удалять нечего, расходов нет')
        return 
    title_1 = input('Введите название расхода для удаления: ')
    for el in expenses:
        if el.title == title_1:
            expenses.remove(el)
            print(f'Успешное удаление {title_1}')
            return
    print('Нет расхода с таким названием ')

def show_max_sum(exp: list[float]) -> None:
    if not exp:
        print('Расходы отсутствуют, поэтому считать нечего')
        return
    max_sum = max(exp)
    for el in expenses:
        if el.amount == max_sum:
            print(f'Самый большой расход: Название: {el.title}, Категория: {el.category}, Сумма расхода {max_sum}')

if __name__ == '__main__':
    expenses = []
    while True:
        print_menu()
        choise = input('Выберите действие от 1 до 7: ')
        if choise == '7':
            print('Выходим из программы, пока')
            break

        elif choise == '1':
            print('Выбрали "1", сейчас добавим')
            title = input('Введите название расхода: ')
            category = input('Введите категорию расхода: ')
            amount = float(input('Введите сумму расхода: '))
            expenses.append(Expense(title, category, amount))
            print('Расход добавлен!')

        elif choise == '2':
            show_all_expenses(expenses)

        elif choise == '3':
            show_all_sum(add_sum(expenses))

        elif choise == '4':
            show_static_category(expenses)

        elif choise == '5':
            del_expenses(expenses)

        elif choise == '6':
            show_max_sum(add_sum(expenses))

        else:
            print('Не верное действие, введи число от 1 до 7')
            
