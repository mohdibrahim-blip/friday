from __future__ import annotations

import os
from typing import Optional

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from webdriver_manager.chrome import ChromeDriverManager


class BrowserService:

    def __init__(self):

        self._driver = None

    # ==================================================
    # Driver
    # ==================================================

    def _ensure_driver(self):

        if self._driver is not None:
            return

        profile = r"C:\Users\mohdi\FRIDAY\ChromeProfile"

        os.makedirs(profile, exist_ok=True)

        options = webdriver.ChromeOptions()

        options.add_argument(f"--user-data-dir={profile}")
        options.add_argument("--start-maximized")
        options.add_argument("--disable-notifications")
        options.add_argument("--no-first-run")
        options.add_experimental_option(
            "excludeSwitches",
            ["enable-automation"]
        )
        options.add_experimental_option(
            "useAutomationExtension",
            False
        )

        self._driver = webdriver.Chrome(
            service=Service(
                ChromeDriverManager().install()
            ),
            options=options
        )

        self._driver.execute_script(
            """
            Object.defineProperty(
                navigator,
                'webdriver',
                {
                    get: () => undefined
                }
            );
            """
        )

    # ==================================================
    # Helpers
    # ==================================================

    def _wait(self, timeout: int = 10):

        self._ensure_driver()

        return WebDriverWait(
            self._driver,
            timeout
        )

    def _find(self, by, value, timeout: int = 10):

        return self._wait(timeout).until(

            EC.presence_of_element_located(
                (by, value)
            )

        )

    def _click_element(self, element):

        try:
            element.click()
            return

        except Exception:

          pass

        try:

            self._driver.execute_script("arguments[0].scrollIntoView({block:'center'});",)
            element
            element.click()
            return

        except Exception:

         pass

        self._driver.execute_script(
        "arguments[0].scrollIntoView({block:'center'});",
        element)

        self._driver.execute_script(
        "arguments[0].click();",
        element)
    # ==================================================
    # Browser
    # ==================================================

    def open(self, url: Optional[str] = None):

        self._ensure_driver()

        target = (url or "").strip()

        if not target:

            target = "https://www.google.com"

        elif not target.startswith(("http://", "https://")):

            if "." not in target:

                target = f"https://www.{target}.com"

            else:

                target = "https://" + target

        self._driver.get(target)

        return True, f"Opened {target}"
    def new_tab(self):
        self._ensure_driver()

        try:
         self._driver.switch_to.new_window("tab")
         self._driver.get("https://www.google.com")
         return True, "Opened a new tab."

        except Exception as exc:
         return False, f"Couldn't open a new tab: {exc}"
        
    def switch_tab(self, index: int):

        self._ensure_driver()

        try:

            handles = self._driver.window_handles

            if index < 1 or index > len(handles):

             return False, f"There are only {len(handles)} tab(s)."

            self._driver.switch_to.window(
            handles[index - 1]
            )

            return True, f"Switched to tab {index}."

        except Exception as exc:

         return False, f"Couldn't switch tabs: {exc}"           
    # ==================================================
    # Search
    # ==================================================

    def search(self, query: str):

        try:

            self.open("google")

            box = self._find(By.NAME, "q")

            box.clear()

            box.send_keys(query)

            box.send_keys(Keys.ENTER)

            return True, f"Searched '{query}'."

        except Exception as exc:

            return False, f"Search failed: {exc}"

    # ==================================================
    # Click
    # ==================================================

    def click(self, text: str):

        try:

            element = self._wait().until(

                EC.element_to_be_clickable(

                    (
                        By.PARTIAL_LINK_TEXT,
                        text
                    )

                )

            )

            self._click_element(element)

            return True, f"Clicked '{text}'."

        except Exception:

            try:

                element = self._wait().until(

                    EC.element_to_be_clickable(

                        (
                            By.XPATH,
                            f"//*[contains(normalize-space(), '{text}')]"
                        )

                    )

                )

                self._click_element(element)

                return True, f"Clicked '{text}'."

            except Exception as exc:

                return False, f"Click failed: {exc}"

    # ==================================================
    # Typing
    # ==================================================

    def type_into(self, locator, text: str):

        try:

            element = self._wait().until(

                EC.element_to_be_clickable(locator)

            )

            element.clear()

            element.send_keys(text)

            return True, f"Typed '{text}'."

        except Exception as exc:

            return False, f"Typing failed: {exc}"

    def type_search_box(self, text: str):

        return self.type_into(

            (By.NAME, "q"),

            text

        )

    def type_active(self, text: str):

        try:

            active = self._driver.switch_to.active_element

            active.send_keys(text)

            return True, f"Typed '{text}'."

        except Exception as exc:

            return False, f"Typing failed: {exc}"

    # ==================================================
    # Navigation
    # ==================================================
    def back(self):

     self._ensure_driver()

     try:

        old = self._driver.current_url

        self._driver.back()

        self._wait(5).until(
            lambda d: d.current_url != old
        )

        return True, "Went back."

     except Exception as exc:
 
        return False, f"Back failed: {exc}"
    def forward(self):

     self._ensure_driver()

     try:
        old = self._driver.current_url

        self._driver.forward()

        self._wait(5).until(
            lambda d: d.current_url != old
        )


        return True, "Went forward."

     except Exception as exc:

        return False, f"Forward failed: {exc}"
    def refresh(self):

     self._ensure_driver()

     try:

        self._driver.refresh()

        return True, "Page refreshed."

     except Exception as exc:

        return False, f"Refresh failed: {exc}"

    def close(self):

        if self._driver:

            self._driver.quit()

            self._driver = None

            return True, "Browser closed."

        return True, "No browser is open."
    