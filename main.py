import os
import logging
import requests
from terminaltables import AsciiTable
from dotenv import load_dotenv

logging.basicConfig(level=logging.ERROR, format="%(levelname)s: %(message)s")

HABR_URL = "https://career.habr.com/api/frontend/vacancies"
SUPERJOB_URL = "https://api.superjob.ru/2.0/vacancies/"
LANGUAGES = ["Python", "Java", "JavaScript", "TypeScript", "PHP", "C++", "C#", "Go", "Ruby"]


def predict_salary(salary_from, salary_to):
    if salary_from and salary_to:
        return (salary_from + salary_to) / 2
    if salary_from:
        return salary_from * 1.2
    if salary_to:
        return salary_to * 0.8
    return None


def predict_rub_salary_habr(vacancy):
    salary = vacancy.get("salary")
    if not salary or salary.get("currency") != "rur":
        return None
    return predict_salary(salary.get("from"), salary.get("to"))


def predict_rub_salary_superjob(vacancy):
    if vacancy.get("currency") != "rub":
        return None
    return predict_salary(vacancy.get("payment_from"), vacancy.get("payment_to"))


def get_habr_stats(language):
    page, vacancies = 1, []
    while True:
        params = {
            "q": language,
            "page": page,
            "per_page": 25,
        }
        response = requests.get(HABR_URL, params=params)
        if not response.ok:
            logging.error(f"HABR HTTP {response.status_code} for '{language}' page {page}")
            break
        items = response.json().get("list", [])
        if not items:
            break
        vacancies.extend(items)
        page += 1

    salaries = [s for v in vacancies if (s := predict_rub_salary_habr(v))]
    return {
        "vacancies_found": len(vacancies),
        "vacancies_processed": len(salaries),
        "average_salary": int(sum(salaries) / len(salaries)) if salaries else 0,
    }


def get_superjob_stats(language, secret_key):
    headers = {"X-Api-App-Id": secret_key}
    page, vacancies = 0, []
    while True:
        params = {
            "town": 4,
            "catalogues": 48,
            "keyword": language,
            "page": page,
            "count": 100,
        }
        response = requests.get(SUPERJOB_URL, headers=headers, params=params)
        if not response.ok:
            logging.error(f"SuperJob HTTP {response.status_code} for '{language}' page {page}")
            break
        items = response.json().get("objects", [])
        if not items:
            break
        vacancies.extend(items)
        page += 1

    salaries = [s for v in vacancies if (s := predict_rub_salary_superjob(v))]
    return {
        "vacancies_found": len(vacancies),
        "vacancies_processed": len(salaries),
        "average_salary": int(sum(salaries) / len(salaries)) if salaries else 0,
    }


def print_table(stats, title):
    header = [["Язык", "Найдено вакансий", "Обработано вакансий", "Средняя зарплата"]]
    rows = [[lang, s["vacancies_found"], s["vacancies_processed"], s["average_salary"]]
            for lang, s in stats.items()]
    print(AsciiTable(header + rows, title).table)


def main():
    load_dotenv()
    secret_key = os.getenv("SJ_SECRET_KEY")

    habr_stats = {lang: get_habr_stats(lang) for lang in LANGUAGES}
    superjob_stats = {lang: get_superjob_stats(lang, secret_key) for lang in LANGUAGES}

    print_table(habr_stats, "Habr Moscow")
    print_table(superjob_stats, "SuperJob Moscow")


if __name__ == "__main__":
    main()