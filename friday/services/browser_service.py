from __future__ import annotations

import os
import urllib.parse
import webbrowser
from typing import Optional

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from webdriver_manager.chrome import ChromeDriverManager

from friday.config.config import BROWSER_PROFILE_DIR


class BrowserService:

    def __init__(self, profile_dir: Optional[str] = None):

        self._driver = None
        self._profile_dir = profile_dir or str(BROWSER_PROFILE_DIR)

    # ==================================================
    # Driver
    # ==================================================

    def _ensure_driver(self):

        if self._driver is not None:
            return

        profile = self._profile_dir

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
            self._driver.execute_script("arguments[0].scrollIntoView({block:'center'});", element)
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
    def all_inputs(self):

        self._ensure_driver()

        return self._driver.find_elements(

        By.CSS_SELECTOR,

        """
        input,
        textarea,
        [contenteditable='true']
        """

        )
    def all_buttons(self):

      self._ensure_driver()

      return self._driver.find_elements(

        By.CSS_SELECTOR,

        """
        button,
        input[type='submit'],
        input[type='button'],
        [role='button']
        """

      )
    def all_links(self):

      self._ensure_driver()

      return self._driver.find_elements(

        By.TAG_NAME,

        "a"

      )  
    def visible_text(self, element):
 
      try:

        return element.text.strip()

      except:

        return ""
    # ==================================================
    # Browser
    # ==================================================
    def current_url(self):

      self._ensure_driver()

      return self._driver.current_url.lower()


    def current_domain(self):

        url = self.current_url()

        url = url.replace("https://", "")
        url = url.replace("http://", "")
        url = url.replace("www.", "")

        return url.split("/")[0]

    def open(self, url: Optional[str] = None):
        """
        Open a URL or search query.

        Uses webbrowser (default browser) for simple opens and searches.
        Uses Selenium only when needed for interactive commands (click/type/scroll).
        """
        target = (url or "").strip()

        if not target:
            target = "https://www.google.com"

        elif not target.startswith(("http://", "https://")):
            # Known site name mapping
            known_sites = {
                "youtube": "https://www.youtube.com",
                "google": "https://www.google.com",
                "github": "https://github.com",
                "reddit": "https://www.reddit.com",
                "gmail": "https://mail.google.com",
                "wikipedia": "https://www.wikipedia.org",
                "twitter": "https://x.com",
                "x": "https://x.com",
                "facebook": "https://www.facebook.com",
                "linkedin": "https://www.linkedin.com",
                "stackoverflow": "https://stackoverflow.com",
            }

            target_lower = target.lower().strip()

            # Check if it's a known site name (exact match)
            if target_lower in known_sites:
                target = known_sites[target_lower]

            # Check if it looks like a domain (contains dot, no spaces)
            elif "." in target and " " not in target:
                target = "https://" + target

            # Otherwise treat as search query
            else:
                query = target_lower

                # Remove leading search phrases
                search_phrases = [
                    "search the web for",
                    "search online for",
                    "search for",
                    "look up",
                    "google",
                    "go online and search for",
                    "search",
                ]
                for phrase in search_phrases:
                    if query.startswith(phrase):
                        query = query[len(phrase):].strip()
                        break

                target = f"https://www.google.com/search?q={urllib.parse.quote(query)}"

        # For simple navigation and searches, use webbrowser (user's default browser)
        # Only use Selenium for interactive commands that need it
        try:
            webbrowser.open(target)
            return True, f"Opened {target}"
        except Exception as e:
            return False, f"Failed to open {target}: {e}"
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
    def next_tab(self):
        self._ensure_driver()
        try:

            handles = self._driver.window_handles
 
            current = self._driver.current_window_handle

            index = handles.index(current)

            index = (index + 1) % len(handles)

            self._driver.switch_to.window(handles[index])

            return True, "Switched to next tab."

        except Exception as exc:

         return False, f"Next tab failed: {exc}"    
    def previous_tab(self):

        self._ensure_driver()

        try:

            handles = self._driver.window_handles

            current = self._driver.current_window_handle

            index = handles.index(current)

            index = (index - 1) % len(handles)

            self._driver.switch_to.window(handles[index])

            return True, "Switched to previous tab."

        except Exception as exc:

         return False, f"Previous tab failed: {exc}"           
       #==================================================
       #Search
       #==================================================

    def search(self, query: str):

      self._ensure_driver()

      try:

        box = self.best_search_box()

        if box:

            box.clear()

            box.send_keys(query)

            box.send_keys(Keys.ENTER)

            return True, f"Searched '{query}'."

        self.open("google")

        box = self.best_search_box()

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

    def scroll(self, direction: str = "down", amount: int = 500):
        self._ensure_driver()

        try:
            if direction == "up":
                self._driver.execute_script(
                    "window.scrollBy(0, -arguments[0]);",
                    amount
                )
            else:
                self._driver.execute_script(
                    "window.scrollBy(0, arguments[0]);",
                    amount
                )
            return True, f"Scrolled {direction}."

        except Exception as exc:
            return False, f"Scroll failed: {exc}"

    def find_inputs(self):

       self._ensure_driver()

       return self._driver.find_elements(

        By.XPATH,

        """
        //input[
            @type='text'
            or @type='search'
            or not(@type)
        ]
        |
        //textarea
        """

        )
    def best_search_box(self):

      inputs = self.find_inputs()

      if not inputs:
        return None

      priorities = (

        "search",

        "q",

        "search_query",

        "query",

      )

      for word in priorities:

        for element in inputs:

            attrs = " ".join(

                str(

                    element.get_attribute(attr) or ""

                ).lower()

                for attr in (

                    "name",

                    "id",

                    "placeholder",

                    "aria-label",

                    "type"

                )

            )

            if word in attrs:

                return element

      return inputs[0]
    def find_buttons(self):

     self._ensure_driver()

     return self._driver.find_elements(

        By.XPATH,

        """
        //button
        |
        //input[@type='submit']
        |
        //*[@role='button']
        |
        //a[@role='button']
        """

     )
    def find_links(self):

     self._ensure_driver()

     return self._driver.find_elements(

        By.TAG_NAME,

        "a"

     )

    def close(self):

        if self._driver:

            self._driver.quit()

            self._driver = None

            return True, "Browser closed."

        return True, "No browser is open."
    