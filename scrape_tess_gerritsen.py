import json
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    NoSuchElementException, TimeoutException, WebDriverException
)


service = Service('./chromedriver')
driver = webdriver.Chrome(service=service)
wait = WebDriverWait(driver, 10)

URL = ('https://katalogi.bn.org.pl/discovery/search?query=any,contains,Tess%20Gerritsen&'
       'tab=LibraryCatalog&search_scope=NLOP_IZ_NZ&vid=48OMNIS_NLOP:48OMNIS_NLOP&'
       'mfacet=lds04,include,Ksi%C4%85%C5%BCki,1&mfacet=lang,include,pol,1&lang=pl&offset=0')

driver.get(URL)

def is_last_page():
    try:
        next_button = driver.find_element(By.CSS_SELECTOR, '.counter-next')
        return 'ng-hide' in next_button.get_attribute('class')
    except NoSuchElementException:
        return True

def get_all_links():
    links = set()
    while True:
        try:
            wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, '.list-item-wrapper h3 a')))
            boxes = driver.find_elements(By.CSS_SELECTOR, '.list-item-wrapper h3 a')
            for box in boxes:
                href = box.get_attribute('href')
                if href:
                    links.add(href)
        except TimeoutException:
            print("Nie znaleziono elementów na stronie, przerwano pobieranie linków.")
            break

        if is_last_page():
            break

        try:
            next_button = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, '.counter-next')))
            next_button.click()
            wait.until(EC.staleness_of(boxes[0]))  # czekaj aż poprzednia lista zniknie
        except (TimeoutException, WebDriverException):
            print("Nie udało się kliknąć przycisku następnej strony.")
            break
    return list(links)

def extract_book_data(link):
    book = {'link': link}
    try:
        driver.get(link)
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, '#details .section-body .layout-row')))
        details = driver.find_elements(By.CSS_SELECTOR, '#details .section-body .layout-row')
        for detail in details:
            try:
                name = detail.find_element(By.CSS_SELECTOR, '.flex-gt-xs-25.flex-gt-sm-20.flex').text.strip()
                value = detail.find_element(By.CSS_SELECTOR, '.item-details-element-container.flex').text.strip()
                if name and value:
                    book[name] = value
            except NoSuchElementException:
                continue
    except TimeoutException:
        print(f"Timeout przy ładowaniu szczegółów dla {link}")
    except WebDriverException as e:
        print(f'Błąd WebDriver przy przetwarzaniu {link}: {e}')
    return book

def main():
    links = get_all_links()
    print(f'\nZnaleziono {len(links)} unikalnych linków.')

    books = []
    for idx, link in enumerate(links):
        print(f'[{idx + 1}/{len(links)}] Przetwarzanie: {link}')
        book_data = extract_book_data(link)
        books.append(book_data)

    with open('books_tess_gerritsen.json', 'w', encoding='utf-8') as f:
        json.dump(books, f, indent=2, ensure_ascii=False)

    print(f'\nZapisano {len(books)} książek do pliku "books_tess_gerritsen.json".')
    driver.quit()

if __name__ == '__main__':
    main()
