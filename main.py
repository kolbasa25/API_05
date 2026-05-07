import os
import logging
import requests
from terminaltables import AsciiTable
from dotenv import load_dotenv

logger = logging.getLogger(__file__)

HABR_URL = "https://career.habr.com/api/frontend/vacancies"
SUPERJOB_URL = "https://api.superjob.ru/2.0/vacancies/"
LANGUAGES = ["Python", "Java", "JavaScript", "TypeScript", "PHP", "C++", "C#", "Go", "Ruby"]
MOSCOW_TOWN_ID = 4
DEVELOPMENT_CATALOGUE_ID = 48
VACANCIES_PER_PAGE_HABR = 25
VACANCIES_PER_PAGE_SUPERJOB = 100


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
    total_found = 0
    while True:
        params = {
            "q": language,
            "page": page,
            "per_page": VACANCIES_PER_PAGE_HABR,
        }
        response = requests.get(HABR_URL, params=params)
        if not response.ok:
            logger.error(f"HABR HTTP {response.status_code} for '{language}' page {page}")
            break
        payload = response.json()
        page_vacancies = payload.get("list", [])
        total_found = payload.get("meta", {}).get("totalResults", 0)
        if not page_vacancies:
            break
        vacancies.extend(page_vacancies)
        page += 1

    predicted_salaries = [salary for vacancy in vacancies
                         if (salary := predict_rub_salary_habr(vacancy)) and salary > 0]
    return {
        "vacancies_found": total_found,
        "vacancies_processed": len(predicted_salaries),
        "average_salary": int(sum(predicted_salaries) / len(predicted_salaries)) if predicted_salaries else 0,
    }


def get_superjob_stats(language, secret_key):
    headers = {"X-Api-App-Id": secret_key}
    page, vacancies = 0, []
    total_found = 0
    while True:
        params = {
            "town": MOSCOW_TOWN_ID,
            "catalogues": DEVELOPMENT_CATALOGUE_ID,
            "keyword": language,
            "page": page,
            "count": VACANCIES_PER_PAGE_SUPERJOB,
        }
        response = requests.get(SUPERJOB_URL, headers=headers, params=params)
        if not response.ok:
            logger.error(f"SuperJob HTTP {response.status_code} for '{language}' page {page}")
            break
        payload = response.json()
        page_vacancies = payload.get("objects", [])
        total_found = payload.get("total", 0)
        if not page_vacancies:
            break
        vacancies.extend(page_vacancies)
        page += 1

    predicted_salaries = [salary for vacancy in vacancies
                         if (salary := predict_rub_salary_superjob(vacancy)) and salary > 0]
    return {
        "vacancies_found": total_found,
        "vacancies_processed": len(predicted_salaries),
        "average_salary": int(sum(predicted_salaries) / len(predicted_salaries)) if predicted_salaries else 0,
    }


def print_table(languages_stats, title):
    header = [["Язык", "Найдено вакансий", "Обработано вакансий", "Средняя зарплата"]]
    rows = [[language, stats["vacancies_found"], stats["vacancies_processed"], stats["average_salary"]]
            for language, stats in languages_stats.items()]
    print(AsciiTable(header + rows, title).table)


def main():
    load_dotenv()
    secret_key = os.getenv("SJ_SECRET_KEY")

    habr_stats = {language: get_habr_stats(language) for language in LANGUAGES}
    superjob_stats = {language: get_superjob_stats(language, secret_key) for language in LANGUAGES}

    print_table(habr_stats, "Habr Moscow")
    print_table(superjob_stats, "SuperJob Moscow")


if __name__ == "__main__":
    logging.basicConfig(level=logging.ERROR, format="%(levelname)s: %(message)s")
    logger.setLevel(logging.ERROR)
    main()