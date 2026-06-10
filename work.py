import os
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver import ActionChains
from selenium.webdriver.common.keys import Keys
from datetime import date, timedelta
import calendar
import traceback

# 设置Chrome选项
chrome_options = Options()
#chrome_options.add_argument("--headless")  # 无头模式，禁用以查看浏览器窗口
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--disable-dev-shm-usage")
chrome_options.add_argument("--remote-debugging-port=9222")


# 根据操作系统设置Chrome浏览器路径
if os.name == 'nt':  # Windows
    chrome_options.binary_location = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe"
else:  # macOS/Linux
    import platform
    if platform.system() == 'Darwin':  # macOS
        chrome_options.binary_location = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    else:  # Linux
        chrome_options.binary_location = "/usr/bin/google-chrome-stable"

def get_last_day_of_month(year, month):
    """获取指定年月的最后一天"""
    if month == 12:
        return date(year + 1, 1, 1) - timedelta(days=1)
    else:
        return date(year, month + 1, 1) - timedelta(days=1)

def get_workdays_in_month(year, month):
    """获取指定年月的所有工作日（排除周末）"""
    workdays = []
    # 获取该月的第一天和最后一天
    first_day = date(year, month, 1)
    last_day = get_last_day_of_month(year, month)
    
    # 遍历该月的每一天
    current_date = first_day
    while current_date <= last_day:
        # 检查是否为工作日（周一到周五，weekday()返回0-6，0是周一，6是周日）
        if current_date.weekday() < 5:  # 0-4 表示周一到周五
            workdays.append(current_date)
        current_date += timedelta(days=1)
    
    return workdays

def get_current_month_workdays():
    """获取当前月份的所有工作日"""
    today = date.today()
    return get_workdays_in_month(today.year, today.month)

def handle_error_dialog(driver, wait):
    """处理错误对话框"""
    print("\n=== 检查错误对话框 ===")
    
    # 截图用于调试
    take_screenshot(driver, "error_dialog_check.png")
    
    # 多种方式查找错误对话框
    error_dialog_selectors = [
        "div[class*='dialog']",
        "div[class*='modal']",
        "div[class*='popup']",
        "div[class*='alert']",
        "div[id*='dialog']",
        "div[id*='modal']",
        ".ui-dialog",
        ".modal",
        "[role='dialog']"
    ]
    
    error_dialog = None
    
    # 首先尝试通过CSS选择器查找
    for selector in error_dialog_selectors:
        try:
            elements = driver.find_elements(By.CSS_SELECTOR, selector)
            for element in elements:
                if element.is_displayed():
                    print(f"找到可见的对话框元素: {selector}")
                    print(f"对话框内容: {element.text[:200]}...")
                    error_dialog = element
                    break
            if error_dialog:
                break
        except Exception as e:
            print(f"使用选择器 {selector} 查找对话框时出错: {e}")
    
    # 如果没找到，尝试通过文本内容查找
    if not error_dialog:
        try:
            # 查找包含错误文本的元素
            error_texts = ["申請期間が不正です", "エラー", "error", "Error"]
            for error_text in error_texts:
                try:
                    elements = driver.find_elements(By.XPATH, f"//*[contains(text(), '{error_text}')]")
                    for element in elements:
                        if element.is_displayed():
                            print(f"通过文本 '{error_text}' 找到错误元素")
                            print(f"错误元素内容: {element.text}")
                            # 查找父级对话框元素
                            parent = element
                            for _ in range(5):  # 向上查找5级父元素
                                parent = parent.find_element(By.XPATH, "..")
                                if any(cls in parent.get_attribute("class") or "" for cls in ["dialog", "modal", "popup"]):
                                    error_dialog = parent
                                    print(f"找到父级对话框: {parent.get_attribute('class')}")
                                    break
                            if error_dialog:
                                break
                    if error_dialog:
                        break
                except Exception as e:
                    print(f"通过文本 '{error_text}' 查找时出错: {e}")
        except Exception as e:
            print(f"通过文本查找错误对话框时出错: {e}")
    
    if error_dialog:
        print(f"确认找到错误对话框: {error_dialog.get_attribute('outerHTML')[:300]}...")
        
        # 截图保存错误对话框
        take_screenshot(driver, "error_dialog_found.png")
        
        # 多种方式查找并点击确认按钮
        confirm_button_selectors = [
            "button[class*='ok']",
            "button[class*='confirm']",
            "button[id*='ok']",
            "button[id*='confirm']",
            "input[type='button'][value*='OK']",
            "input[type='button'][value*='ok']",
            "input[type='button'][value*='確認']",
            "input[type='submit'][value*='OK']",
            "a[class*='ok']",
            "a[class*='confirm']"
        ]
        
        confirm_button = None
        
        # 在对话框内查找确认按钮
        for selector in confirm_button_selectors:
            try:
                buttons = error_dialog.find_elements(By.CSS_SELECTOR, selector)
                for button in buttons:
                    if button.is_displayed() and button.is_enabled():
                        print(f"在对话框内找到确认按钮: {selector}")
                        print(f"按钮文本: {button.text}")
                        print(f"按钮属性: value={button.get_attribute('value')}, onclick={button.get_attribute('onclick')}")
                        confirm_button = button
                        break
                if confirm_button:
                    break
            except Exception as e:
                print(f"在对话框内使用选择器 {selector} 查找确认按钮时出错: {e}")
        
        # 如果在对话框内没找到，在整个页面查找
        if not confirm_button:
            print("在对话框内未找到确认按钮，在整个页面查找...")
            for selector in confirm_button_selectors:
                try:
                    buttons = driver.find_elements(By.CSS_SELECTOR, selector)
                    for button in buttons:
                        if button.is_displayed() and button.is_enabled():
                            print(f"在页面中找到确认按钮: {selector}")
                            print(f"按钮文本: {button.text}")
                            confirm_button = button
                            break
                    if confirm_button:
                        break
                except Exception as e:
                    print(f"在页面中使用选择器 {selector} 查找确认按钮时出错: {e}")
        
        # 尝试通过XPath查找确认按钮
        if not confirm_button:
            xpath_selectors = [
                "//button[contains(text(), 'OK')]",
                "//button[contains(text(), 'ok')]",
                "//button[contains(text(), '確認')]",
                "//input[@type='button' and contains(@value, 'OK')]",
                "//input[@type='button' and contains(@value, 'ok')]",
                "//input[@type='submit' and contains(@value, 'OK')]"
            ]
            
            for xpath in xpath_selectors:
                try:
                    buttons = driver.find_elements(By.XPATH, xpath)
                    for button in buttons:
                        if button.is_displayed() and button.is_enabled():
                            print(f"通过XPath找到确认按钮: {xpath}")
                            print(f"按钮文本: {button.text}")
                            confirm_button = button
                            break
                    if confirm_button:
                        break
                except Exception as e:
                    print(f"使用XPath {xpath} 查找确认按钮时出错: {e}")
        
        if confirm_button:
            try:
                print(f"尝试点击确认按钮: {confirm_button.get_attribute('outerHTML')[:100]}...")
                
                # 尝试普通点击
                try:
                    confirm_button.click()
                    print("普通点击成功")
                except Exception as e:
                    print(f"普通点击失败: {e}")
                    # 尝试JavaScript点击
                    try:
                        driver.execute_script("arguments[0].click();", confirm_button)
                        print("JavaScript点击成功")
                    except Exception as e2:
                        print(f"JavaScript点击也失败: {e2}")
                        # 尝试按ESC键关闭对话框
                        try:
                            from selenium.webdriver.common.keys import Keys
                            driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
                            print("尝试按ESC键关闭对话框")
                        except Exception as e3:
                            print(f"按ESC键也失败: {e3}")
                
                # 等待对话框消失
                import time
                time.sleep(2)
                
                # 截图确认对话框是否已关闭
                take_screenshot(driver, "after_dialog_close.png")
                
                return True
                
            except Exception as e:
                print(f"点击确认按钮时出错: {e}")
                return True  # 即使点击失败，也返回True表示找到了错误对话框
        else:
            print("未找到确认按钮")
            return True  # 找到了错误对话框但没找到确认按钮
    else:
        print("未找到错误对话框")
        return False

def take_screenshot(driver, filename):
    """截取页面截图用于调试"""
    try:
        driver.save_screenshot(filename)
        print(f"已保存截图: {filename}")
    except Exception as e:
        print(f"截图失败: {e}")

def fill_attendance_for_date(driver, wait, target_date):
    """为指定日期填写考勤信息"""
    print(f"\n=== 开始填写 {target_date} 的考勤信息 ===")
    
    try:
        # 设置日期范围为单日
        set_date_range(driver, wait, target_date, target_date)
        
        # 截图：提交前
        take_screenshot(driver, f"before_submit_{target_date.strftime('%Y%m%d')}.png")
        
        # 提交信息
        print("查找并点击提交按钮...")
        submit_button = wait.until(EC.element_to_be_clickable((By.ID, "js-hcm-conditionOK")))
        submit_button.click()
        print("已点击提交按钮")
        
        # 等待页面响应
        import time
        time.sleep(3)
        
        # 检查是否有错误对话框出现
        if handle_error_dialog(driver, WebDriverWait(driver, 3)):
            print(f"日期 {target_date} 提交失败：出现错误对话框")
            return False
        
        # 等待表格加载完成
        time.sleep(3)
        
        # 截图：填写前
        take_screenshot(driver, f"before_filling_{target_date.strftime('%Y%m%d')}.png")
        
        # 填写考勤信息的逻辑保持不变...
        return fill_attendance_data(driver)
        
    except Exception as e:
        print(f"填写日期 {target_date} 时出错: {e}")
        take_screenshot(driver, f"error_{target_date.strftime('%Y%m%d')}.png")
        return False

def set_date_range(driver, wait, start_date, end_date):
    """设置日期范围 - 改进版本，包含多种设置方法和详细调试信息"""
    print(f"\n=== 开始设置日期范围 ===")
    print(f"目标开始日期: {start_date} ({start_date.year}/{start_date.month:02d}/{start_date.day:02d})")
    print(f"目标结束日期: {end_date} ({end_date.year}/{end_date.month:02d}/{end_date.day:02d})")
    
    # 截图 - 设置前
    take_screenshot(driver, "before_date_setting.png")
    
    try:
        # 查找日期输入框元素
        print("正在查找日期输入框元素...")
        start_date_year = wait.until(EC.presence_of_element_located((By.ID, "DateRangeInfo-StartDate_Year")))
        start_date_month = wait.until(EC.presence_of_element_located((By.ID, "DateRangeInfo-StartDate_Month")))
        start_date_day = wait.until(EC.presence_of_element_located((By.ID, "DateRangeInfo-StartDate_Day")))

        end_date_year = wait.until(EC.presence_of_element_located((By.ID, "DateRangeInfo-EndDate_Year")))
        end_date_month = wait.until(EC.presence_of_element_located((By.ID, "DateRangeInfo-EndDate_Month")))
        end_date_day = wait.until(EC.presence_of_element_located((By.ID, "DateRangeInfo-EndDate_Day")))
        print("所有日期输入框元素已找到")
        
        # 打印当前值
        print(f"\n当前开始日期值: {start_date_year.get_attribute('value')}/{start_date_month.get_attribute('value')}/{start_date_day.get_attribute('value')}")
        print(f"当前结束日期值: {end_date_year.get_attribute('value')}/{end_date_month.get_attribute('value')}/{end_date_day.get_attribute('value')}")
        
        # 方法1: 使用JavaScript直接设置value属性
        print("\n尝试方法1: 使用JavaScript设置value属性")
        driver.execute_script(f"arguments[0].value = '{start_date.year}';", start_date_year)
        driver.execute_script(f"arguments[0].value = '{start_date.month:02d}';", start_date_month)
        driver.execute_script(f"arguments[0].value = '{start_date.day:02d}';", start_date_day)
        
        driver.execute_script(f"arguments[0].value = '{end_date.year}';", end_date_year)
        driver.execute_script(f"arguments[0].value = '{end_date.month:02d}';", end_date_month)
        driver.execute_script(f"arguments[0].value = '{end_date.day:02d}';", end_date_day)
        
        # 触发change事件
        print("触发change事件...")
        for element in [start_date_year, start_date_month, start_date_day, end_date_year, end_date_month, end_date_day]:
            driver.execute_script("arguments[0].dispatchEvent(new Event('change', {bubbles: true}));", element)
            driver.execute_script("arguments[0].dispatchEvent(new Event('blur', {bubbles: true}));", element)
        
        # 验证设置后的值
        import time
        time.sleep(1)  # 等待页面处理
        print(f"\n设置后开始日期值: {start_date_year.get_attribute('value')}/{start_date_month.get_attribute('value')}/{start_date_day.get_attribute('value')}")
        print(f"设置后结束日期值: {end_date_year.get_attribute('value')}/{end_date_month.get_attribute('value')}/{end_date_day.get_attribute('value')}")
        
        # 如果JavaScript方法失败，尝试传统方法
        if (start_date_year.get_attribute('value') != str(start_date.year) or 
            start_date_month.get_attribute('value') != f"{start_date.month:02d}"):
            
            print("\n方法1失败，尝试方法2: 使用clear和send_keys")
            # 设置开始日期
            start_date_year.clear()
            start_date_year.send_keys(str(start_date.year))
            start_date_month.clear()
            start_date_month.send_keys(f"{start_date.month:02d}")
            start_date_day.clear()
            start_date_day.send_keys(f"{start_date.day:02d}")

            # 设置结束日期
            end_date_year.clear()
            end_date_year.send_keys(str(end_date.year))
            end_date_month.clear()
            end_date_month.send_keys(f"{end_date.month:02d}")
            end_date_day.clear()
            end_date_day.send_keys(f"{end_date.day:02d}")
            
            # 再次触发事件
            for element in [start_date_year, start_date_month, start_date_day, end_date_year, end_date_month, end_date_day]:
                driver.execute_script("arguments[0].dispatchEvent(new Event('change', {bubbles: true}));", element)
                driver.execute_script("arguments[0].dispatchEvent(new Event('blur', {bubbles: true}));", element)
        
        # 截图 - 设置后
        take_screenshot(driver, "after_date_setting.png")
        
        print(f"\n=== 日期设置完成 ===")
        print(f"已设置申请期间: {start_date} 至 {end_date}")
        
        # 验证设置是否成功
        final_start_year = start_date_year.get_attribute('value')
        final_start_month = start_date_month.get_attribute('value')
        final_start_day = start_date_day.get_attribute('value')
        final_end_year = end_date_year.get_attribute('value')
        final_end_month = end_date_month.get_attribute('value')
        final_end_day = end_date_day.get_attribute('value')
        
        # 检查设置是否成功 - 支持多种日期格式
        expected_start_month = [f"{start_date.month:02d}", str(start_date.month)]
        expected_start_day = [f"{start_date.day:02d}", str(start_date.day)]
        expected_end_month = [f"{end_date.month:02d}", str(end_date.month)]
        expected_end_day = [f"{end_date.day:02d}", str(end_date.day)]
        
        print(f"验证日期设置:")
        print(f"  开始年份: 期望={start_date.year}, 实际={final_start_year}")
        print(f"  开始月份: 期望={expected_start_month}, 实际={final_start_month}")
        print(f"  开始日期: 期望={expected_start_day}, 实际={final_start_day}")
        print(f"  结束年份: 期望={end_date.year}, 实际={final_end_year}")
        print(f"  结束月份: 期望={expected_end_month}, 实际={final_end_month}")
        print(f"  结束日期: 期望={expected_end_day}, 实际={final_end_day}")
        
        if (final_start_year == str(start_date.year) and 
            final_start_month in expected_start_month and 
            final_start_day in expected_start_day and
            final_end_year == str(end_date.year) and 
            final_end_month in expected_end_month and 
            final_end_day in expected_end_day):
            print("✓ 日期设置验证成功")
            
            # 查找并点击OK按钮
            print("\n正在查找OK按钮...")
            try:
                # 尝试多种可能的OK按钮选择器
                ok_button_selectors = [
                    "input[type='button'][value='OK']",
                    "input[type='submit'][value='OK']", 
                    "button[type='button']:contains('OK')",
                    "button[type='submit']:contains('OK')",
                    "input[value='OK']",
                    "button:contains('OK')",
                    "input[type='button'][value='确定']",
                    "button:contains('确定')",
                    "input[onclick*='submit']",
                    "button[onclick*='submit']"
                ]
                
                ok_button = None
                for selector in ok_button_selectors:
                    try:
                        if ':contains(' in selector:
                            # 对于包含文本的选择器，使用XPath
                            if 'OK' in selector:
                                xpath = "//button[contains(text(), 'OK')] | //input[@value='OK']"
                            else:
                                xpath = "//button[contains(text(), '确定')] | //input[@value='确定']"
                            elements = driver.find_elements(By.XPATH, xpath)
                        else:
                            elements = driver.find_elements(By.CSS_SELECTOR, selector)
                        
                        if elements:
                            # 找到可见且可点击的按钮
                            for element in elements:
                                if element.is_displayed() and element.is_enabled():
                                    ok_button = element
                                    print(f"找到OK按钮: {selector}")
                                    break
                        
                        if ok_button:
                            break
                    except Exception as e:
                        continue
                
                if ok_button:
                    print("点击OK按钮...")
                    # 截图 - 点击前
                    take_screenshot(driver, "before_ok_click.png")
                    
                    # 尝试点击OK按钮
                    try:
                        ok_button.click()
                        print("✓ OK按钮点击成功")
                    except Exception as e:
                        print(f"普通点击失败，尝试JavaScript点击: {e}")
                        driver.execute_script("arguments[0].click();", ok_button)
                        print("✓ JavaScript点击OK按钮成功")
                    
                    # 等待页面响应
                    time.sleep(2)
                    
                    # 截图 - 点击后
                    take_screenshot(driver, "after_ok_click.png")
                    
                    print("✓ 日期设置对话框已关闭")
                    return True
                else:
                    print("❌ 未找到OK按钮，尝试按Enter键")
                    # 如果找不到OK按钮，尝试按Enter键
                    from selenium.webdriver.common.keys import Keys
                    driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ENTER)
                    time.sleep(2)
                    print("✓ 已按Enter键确认")
                    return True
                    
            except Exception as e:
                print(f"点击OK按钮时出错: {e}")
                take_screenshot(driver, "ok_button_error.png")
                return False
        else:
            print("❌ 日期设置验证失败")
            return False
        
    except Exception as e:
        print(f"设置日期时出错: {e}")
        take_screenshot(driver, "date_setting_error.png")
        return False

def fill_attendance_for_date(driver, wait, target_date):
    """为指定日期填写考勤数据（已废弃，现在直接使用fill_attendance_data）"""
    print(f"\n=== 开始处理日期: {target_date} ===")
    
    try:
        # 直接调用填写考勤数据函数，不再设置日期和提交
        fill_attendance_data(driver)
        
        print(f"✓ 日期 {target_date} 考勤数据填写完成")
        return True
        
    except Exception as e:
        print(f"处理日期 {target_date} 时出错: {e}")
        take_screenshot(driver, f"error_{target_date.strftime('%Y%m%d')}.png")
        return False

def fill_all_attendance_data(driver, workdays):
    """一次性填写所有工作日的考勤数据"""
    try:
        # 等待页面稳定
        import time
        time.sleep(5)
        
        print(f"\n=== 开始批量填写 {len(workdays)} 个工作日的考勤信息 ===")
        
        # 先打印页面的基本信息
        print(f"当前页面URL: {driver.current_url}")
        print(f"页面标题: {driver.title}")
        
        # 查找考勤相关的td元素
        # 1. 查找带有data-custom-label的td元素（出勤時刻、退出時刻）
        labeled_tds = driver.find_elements(By.CSS_SELECTOR, "td[data-custom-label]")
        print(f"找到 {len(labeled_tds)} 个带有data-custom-label的td元素")
        
        # 2. 查找勤務体系的td元素（data-ctype="sys"）
        sys_tds = driver.find_elements(By.CSS_SELECTOR, "td[data-ctype='sys']")
        print(f"找到 {len(sys_tds)} 个勤務体系td元素")
        
        # 分别处理不同类型的td元素，避免重复计数
        print(f"将分别处理 {len(sys_tds)} 个勤務体系元素和 {len(labeled_tds)} 个时间元素")
        
        # 立即保存页面源码用于调试
        try:
            with open('debug_page_source.html', 'w', encoding='utf-8') as f:
                f.write(driver.page_source)
            print("页面源码已保存到 debug_page_source.html")
        except Exception as e:
            print(f"保存页面源码失败: {e}")
        
        # 保存截图用于调试
        try:
            driver.save_screenshot('debug_screenshot.png')
            print("页面截图已保存到 debug_screenshot.png")
        except Exception as e:
            print(f"保存截图失败: {e}")
        
        # 如果没有找到元素，尝试重新加载页面
        if len(labeled_tds) == 0 and len(sys_tds) == 0:
            print("未找到考勤元素，尝试刷新页面...")
            driver.refresh()
            time.sleep(5)
            labeled_tds = driver.find_elements(By.CSS_SELECTOR, "td[data-custom-label]")
            sys_tds = driver.find_elements(By.CSS_SELECTOR, "td[data-ctype='sys']")
            print(f"刷新后找到 {len(labeled_tds)} 个时间td元素和 {len(sys_tds)} 个勤務体系td元素")
        
        # 如果仍然没有找到，尝试其他方式查找
        if len(labeled_tds) == 0 and len(sys_tds) == 0:
            print("仍未找到带有data-custom-label的TD元素，尝试查找所有TD元素")
            all_tds = driver.find_elements(By.TAG_NAME, "td")
            print(f"找到 {len(all_tds)} 个TD元素")
            
            # 查找包含特定文本的TD元素
            for i, td in enumerate(all_tds[:30]):  # 只检查前30个
                try:
                    text = td.text.strip()
                    if text and ("勤務" in text or "出勤" in text or "退出" in text):
                        print(f"TD {i+1}: '{text}'")
                        # 检查是否有输入框
                        inputs = td.find_elements(By.TAG_NAME, "input")
                        selects = td.find_elements(By.TAG_NAME, "select")
                        print(f"  - 输入框: {len(inputs)} 个, 下拉框: {len(selects)} 个")
                        if inputs:
                            for j, inp in enumerate(inputs):
                                inp_type = inp.get_attribute('type')
                                inp_name = inp.get_attribute('name')
                                print(f"    输入框{j+1}: type={inp_type}, name={inp_name}")
                        if selects:
                            for j, sel in enumerate(selects):
                                sel_name = sel.get_attribute('name')
                                print(f"    下拉框{j+1}: name={sel_name}")
                except Exception as e:
                    continue
            
            # 也尝试查找表格结构
            tables = driver.find_elements(By.TAG_NAME, "table")
            print(f"找到 {len(tables)} 个表格")
            
            # 尝试查找包含时间输入框的元素
            time_inputs = driver.find_elements(By.CSS_SELECTOR, "input[type='time'], input[name*='time'], input[name*='Time']")
            print(f"找到 {len(time_inputs)} 个时间相关的输入框")
            
            # 尝试查找包含select的元素
            all_selects = driver.find_elements(By.TAG_NAME, "select")
            print(f"找到 {len(all_selects)} 个下拉框")
            
            # 保存页面源码用于调试
            try:
                with open('debug_page_source.html', 'w', encoding='utf-8') as f:
                    f.write(driver.page_source)
                print("页面源码已保存到 debug_page_source.html")
            except Exception as e:
                print(f"保存页面源码失败: {e}")
            
            # 保存截图用于调试
            try:
                driver.save_screenshot('debug_screenshot.png')
                print("页面截图已保存到 debug_screenshot.png")
            except Exception as e:
                print(f"保存截图失败: {e}")
        
        # 统计填写成功的字段数量
        filled_count = {
            "勤務体系": 0,
            "出勤时间": 0,
            "退出时间": 0
        }
        
        # 重新设计处理逻辑：按行处理每个工作日的数据
        print("\n=== 开始按行处理考勤数据 ===")
        
        # 获取所有考勤行（通过查找包含日期的行）
        attendance_rows = driver.find_elements(By.CSS_SELECTOR, "tr")
        valid_rows = []
        
        for row in attendance_rows:
            try:
                # 检查行中是否包含日期信息（工作日）
                date_cells = row.find_elements(By.CSS_SELECTOR, "td")
                if date_cells:
                    # 查找包含日期的单元格
                    for cell in date_cells:
                        cell_text = cell.text.strip()
                        # 检查是否包含日期格式（如：12/01, 2024/12/01等）
                        if cell_text and ('/' in cell_text or '月' in cell_text or '日' in cell_text):
                            valid_rows.append(row)
                            break
            except Exception as e:
                continue
        
        print(f"找到 {len(valid_rows)} 个有效的考勤行")
        
        # 替换为定位右侧滚动区域的数据行，并使用浮层时间输入
        print("定位右侧滚动区域数据行...")

        # 根据workdays只处理工作日对应的data-key前8位
        workday_set = {d.strftime('%Y%m%d') for d in workdays}
        print(f"工作日键集合: {sorted(workday_set)}")
        processed_dates = set()

        def set_time_for_td(td, hour_str, minute_str):
            try:
                # 通过双击确保打开浮层并聚焦
                ActionChains(driver).double_click(td).perform()
                time.sleep(0.2)
                # 如果未出现输入框，退回到单击
                hour_inp = None
                minute_inp = None
                try:
                    wait_local = WebDriverWait(driver, 5)
                    hour_inp = wait_local.until(EC.presence_of_element_located((By.CSS_SELECTOR, "input#time-hour, input[name='time.Hour']")))
                    minute_inp = wait_local.until(EC.presence_of_element_located((By.CSS_SELECTOR, "input#time-minute, input[name='time.Minute']")))
                except Exception:
                    hour_inp = None
                    minute_inp = None
                if not (hour_inp and minute_inp):
                    driver.execute_script("arguments[0].click();", td)
                    time.sleep(0.2)
                    try:
                        wait_local = WebDriverWait(driver, 5)
                        hour_inp = wait_local.until(EC.presence_of_element_located((By.CSS_SELECTOR, "input#time-hour, input[name='time.Hour']")))
                        minute_inp = wait_local.until(EC.presence_of_element_located((By.CSS_SELECTOR, "input#time-minute, input[name='time.Minute']")))
                    except Exception:
                        hour_inp = None
                        minute_inp = None
                if hour_inp and minute_inp:
                    driver.execute_script("arguments[0].value = '';", hour_inp)
                    hour_inp.clear()
                    hour_inp.send_keys(hour_str)
                    driver.execute_script("arguments[0].dispatchEvent(new Event('input', {bubbles: true}));", hour_inp)
                    driver.execute_script("arguments[0].dispatchEvent(new Event('change', {bubbles: true}));", hour_inp)
                    time.sleep(0.1)

                    driver.execute_script("arguments[0].value = '';", minute_inp)
                    minute_inp.clear()
                    minute_inp.send_keys(minute_str)
                    driver.execute_script("arguments[0].dispatchEvent(new Event('input', {bubbles: true}));", minute_inp)
                    driver.execute_script("arguments[0].dispatchEvent(new Event('change', {bubbles: true}));", minute_inp)
                    # 用Enter提交，ESC关闭浮层
                    minute_inp.send_keys(Keys.ENTER)
                    ActionChains(driver).send_keys(Keys.ESCAPE).perform()
                    time.sleep(0.2)

                    # 轮询等待TD文本或title更新
                    expected1 = f"{int(hour_str)}:{minute_str}"
                    expected2 = f"{hour_str}:{minute_str}"
                    val_text = ''
                    val_title = ''
                    for _ in range(50):
                        val_text = (td.text or '').strip()
                        val_title = td.get_attribute('title') or ''
                        if (expected1 in val_text) or (expected2 in val_text) or (expected1 in val_title) or (expected2 in val_title):
                            return True
                        time.sleep(0.2)
                    print(f"时间未生效，td.text='{val_text}', title='{val_title}'")
                    return False
                else:
                    print("❌ 未找到时间浮层输入控件")
                    return False
            except Exception as e:
                print(f"设置时间异常: {e}")
                return False

        def get_visible_right_rows():
            try:
                return driver.find_elements(By.CSS_SELECTOR, "table.js-cm-scrTbl__hScrAreaTbl tbody tr.inputTable__dataRow")
            except Exception:
                return []

        # 定位可滚动容器（虚拟滚动）
        scroll_container = None
        try:
            scroll_container = driver.find_element(By.CSS_SELECTOR, "div.js-cm-scrTbl__vScrBodyDiv")
        except Exception:
            try:
                scroll_container = driver.find_element(By.CSS_SELECTOR, "div.cm-p-scrollTable__vScrollBodyDiv")
            except Exception:
                try:
                    scroll_container = driver.find_element(By.CSS_SELECTOR, "div.js-cm-scrTbl__touchVScrBarDiv")
                except Exception:
                    scroll_container = None
        print(f"虚拟滚动容器找到: {bool(scroll_container)}")

        # 处理函数（单行）
        def process_row(row, idx_label):
            nonlocal filled_count
            try:
                data_key = row.get_attribute('data-key') or ''
                row_date_key = data_key[:8] if len(data_key) >= 8 else ''
                if row_date_key and (row_date_key not in workday_set):
                    print(f"跳过非工作日行: data-key={data_key}")
                    return False
                if row_date_key in processed_dates:
                    print(f"跳过已处理日期行: {row_date_key}")
                    return False

                print(f"\n=== 处理右侧行 {idx_label}，data-key={data_key} ===")
                sys_done = False
                start_done = False
                end_done = False

                # 勤務体系
                try:
                    sys_td = row.find_element(By.CSS_SELECTOR, "td[data-ctype='sys']")
                    code_attr_initial = sys_td.get_attribute("data-code") or ""
                    if not code_attr_initial:
                        try:
                            # 优先通过data-key匹配左侧行
                            left_row_candidates = driver.find_elements(By.CSS_SELECTOR, f"table.js-cm-scrTbl__fixAreaTbl tbody tr.inputTable__dataRow[data-key='{data_key}']")
                            left_row = left_row_candidates[0] if left_row_candidates else None
                            if not left_row:
                                row_id = row.get_attribute('id') or ''
                                if row_id:
                                    left_row_sel = f"table.js-cm-scrTbl__fixAreaTbl tbody tr.inputTable__dataRow#{row_id}"
                                    try:
                                        left_row = driver.find_element(By.CSS_SELECTOR, left_row_sel)
                                    except Exception:
                                        left_row = None
                            if left_row:
                                add_btns = left_row.find_elements(By.CSS_SELECTOR, ".js-addSysBtn")
                                if add_btns:
                                    driver.execute_script("arguments[0].click();", add_btns[0])
                                    time.sleep(0.3)
                                    try:
                                        sys_td = row.find_element(By.CSS_SELECTOR, "td[data-ctype='sys']")
                                    except Exception:
                                        pass
                            else:
                                print("❌ 未找到左侧对应的数据行，无法新增勤務")
                        except Exception as e:
                            print(f"新增勤務操作异常: {e}")
                    driver.execute_script("arguments[0].click();", sys_td)
                    time.sleep(0.2)
                    sys_input = None
                    try:
                        sys_input = driver.find_element(By.CSS_SELECTOR, "input#sys-code, input[name='sys-code']")
                    except Exception:
                        sys_input = None
                    if sys_input:
                        driver.execute_script("arguments[0].value = '';", sys_input)
                        sys_input.clear()
                        sys_input.send_keys("203")
                        driver.execute_script("arguments[0].dispatchEvent(new Event('input', {bubbles: true}));", sys_input)
                        driver.execute_script("arguments[0].dispatchEvent(new Event('change', {bubbles: true}));", sys_input)
                        sys_input.send_keys(Keys.ENTER)
                        ActionChains(driver).send_keys(Keys.ESCAPE).perform()
                        code_attr = ""
                        for _ in range(50):
                            code_attr = sys_td.get_attribute("data-code") or ""
                            if code_attr == "203":
                                break
                            time.sleep(0.2)
                        print(f"勤務体系TD data-code: '{code_attr}'")
                        if code_attr == "203":
                            filled_count["勤務体系"] += 1
                            sys_done = True
                            print("✓ 本行勤務体系设置成功")
                        else:
                            print("❌ 勤務体系设置未生效")
                    else:
                        print("❌ 未找到勤務体系浮层输入控件")
                except Exception as e:
                    print(f"勤務体系处理异常: {e}")

                # 出勤时刻
                if not start_done:
                    start_td = None
                    try:
                        start_candidates = row.find_elements(By.CSS_SELECTOR, "td[data-ctype='time'][data-key$='LaborClock.100']")
                        start_td = start_candidates[0] if start_candidates else None
                        if not start_td:
                            alt = row.find_elements(By.CSS_SELECTOR, "td[data-ctype='time'][data-custom-label*='出勤']")
                            start_td = alt[0] if alt else None
                    except Exception:
                        start_td = None
                    if start_td:
                        print("匹配到出勤时间TD，设置为 09:00")
                        if set_time_for_td(start_td, "09", "00"):
                            filled_count["出勤时间"] += 1
                            start_done = True
                            print("✓ 本行出勤时间设置成功")
                        else:
                            print("❌ 本行出勤时间设置未成功")
                    else:
                        print("❌ 未找到出勤时间TD")

                # 退出时刻
                if not end_done:
                    end_td = None
                    try:
                        end_candidates = row.find_elements(By.CSS_SELECTOR, "td[data-ctype='time'][data-key$='LaborClock.101']")
                        end_td = end_candidates[0] if end_candidates else None
                        if not end_td:
                            alt = row.find_elements(By.CSS_SELECTOR, "td[data-ctype='time'][data-custom-label*='退出'], td[data-ctype='time'][data-custom-label*='退勤']")
                            end_td = alt[0] if alt else None
                    except Exception:
                        end_td = None
                    if end_td:
                        print("匹配到退出时间TD，设置为 18:00")
                        if set_time_for_td(end_td, "18", "00"):
                            filled_count["退出时间"] += 1
                            end_done = True
                            print("✓ 本行退出时间设置成功")
                        else:
                            print("❌ 本行退出时间设置未成功")
                    else:
                        print("❌ 未找到退出时间TD")

                # 标记已处理该日期（避免重复）
                if row_date_key:
                    processed_dates.add(row_date_key)
                return True
            except Exception as e:
                print(f"处理行异常: {e}")
                return False

        # 虚拟滚动遍历所有行
        max_scrolls = 400
        scroll_step = 80
        processed_count_before = len(processed_dates)
        for s in range(max_scrolls):
            visible_rows = get_visible_right_rows()
            print(f"可见右侧数据行: {len(visible_rows)}，已处理日期: {len(processed_dates)}/{len(workday_set)}，滚动步数: {s}")
            for idx, row in enumerate(visible_rows):
                process_row(row, f"{s}-{idx}")
            # 完成所有工作日则退出
            if len(processed_dates) >= len(workday_set):
                print("已遍历完所有工作日对应的行")
                break
            # 执行滚动
            if scroll_container:
                try:
                    driver.execute_script("arguments[0].scrollTop = arguments[0].scrollTop + arguments[1];", scroll_container, scroll_step)
                except Exception as e:
                    print(f"滚动容器失败: {e}")
                    driver.execute_script("window.scrollBy(0, arguments[0]);", scroll_step)
            else:
                driver.execute_script("window.scrollBy(0, arguments[0]);", scroll_step)
            time.sleep(0.25)

        print(f"虚拟滚动完成。累计处理日期: {len(processed_dates)} / {len(workday_set)}")

        # 等待页面更新
        time.sleep(3)
        
        # 验证最终结果（仅日志）
        print("\n=== 验证填写结果 ===")
        hour_inputs = driver.find_elements(By.CSS_SELECTOR, "input[name='time.Hour']")
        minute_inputs = driver.find_elements(By.CSS_SELECTOR, "input[name='time.Minute']")
        for i, (hour_input, minute_input) in enumerate(zip(hour_inputs, minute_inputs)):
            try:
                hour_val = hour_input.get_attribute('value')
                minute_val = minute_input.get_attribute('value')
                print(f"时间输入框组 {i+1}: {hour_val}:{minute_val}")
            except Exception as e:
                print(f"验证时间输入框组 {i+1} 时出错: {e}")
        
        print("\n=== 批量考勤信息填写完成 ===")
        print(f"勤務体系填写成功: {filled_count['勤務体系']} 个")
        print(f"出勤时间填写成功: {filled_count['出勤时间']} 个")
        print(f"退出时间填写成功: {filled_count['退出时间']} 个")
        
        # 保存考勤数据
        save_attendance_data(driver)
        
        return filled_count
    except Exception as e:
        print(f"批量填写考勤信息时出错: {e}")
        take_screenshot(driver, "batch_attendance_filling_error.png")
        raise

def save_attendance_data(driver):
    """保存考勤数据"""
    print("\n=== 保存考勤数据 ===")
    try:
        # 等待页面稳定
        import time
        time.sleep(3)
        
        # 多种方式查找保存按钮
        save_selectors = [
            "button.cm-p-defaultBtn.tm-af-actionBtn.js-saveInputLabor",
            "button[title='下書き保存']",
            "button.js-saveInputLabor",
            "button:contains('下書き保存')",
            ".js-saveInputLabor"
        ]
        
        save_button = None
        for selector in save_selectors:
            try:
                buttons = driver.find_elements(By.CSS_SELECTOR, selector)
                if buttons:
                    save_button = buttons[0]
                    print(f"使用选择器 '{selector}' 找到保存按钮")
                    break
            except Exception as e:
                continue
        
        if save_button:
            # 检查按钮状态
            is_enabled = save_button.is_enabled()
            is_displayed = save_button.is_displayed()
            print(f"保存按钮状态 - 可用: {is_enabled}, 可见: {is_displayed}")
            
            if is_enabled and is_displayed:
                # 尝试点击保存按钮
                try:
                    driver.execute_script("arguments[0].click();", save_button)
                    print("✓ 保存按钮点击成功")
                    
                    # 等待保存完成
                    time.sleep(5)
                    
                    # 验证保存是否成功
                    current_url = driver.current_url
                    print(f"保存后URL: {current_url}")
                    print("✓ 数据已保存")
                    
                except Exception as e:
                    print(f"保存按钮点击失败: {e}")
            else:
                print(f"❌ 保存按钮不可用")
        else:
            print("❌ 未找到保存按钮")
            
    except Exception as e:
        print(f"保存过程中出错: {e}")
        raise

# --- 主程序 ---
driver = None
try:
    # 使用webdriver_manager自动下载和安装ChromeDriver
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)

    try:
        # 打开目标网址
        driver.get("https://hm.obc.jp/a5pct8gcexu5/npkn6fhs9zk6/tmapplylaborresult/")

        # 显式等待，确保元素加载完成
        wait = WebDriverWait(driver, 120)

        # 检查是否被重定向到登录页面
        try:
            login_button = wait.until(EC.element_to_be_clickable((By.LINK_TEXT, "ログインへ戻る")))
            print("检测到登录重定向，点击'ログインへ戻る'按钮。")
            login_button.click()
        except:
            print("未检测到登录重定向。")
            pass

        # 检查是否在登录页面
        try:
            print("尝试登录...")
            username_field = wait.until(EC.presence_of_element_located((By.NAME, "OBCID")))
            username_field.send_keys("xxx@linkstec.com")
            checkAuthPolisyBtn = wait.until(EC.element_to_be_clickable((By.ID, "checkAuthPolisyBtn")))
            checkAuthPolisyBtn.click()
            password_field = wait.until(EC.presence_of_element_located((By.NAME, "Password")))
            password_field.send_keys("xxx")
            loginBtn = wait.until(EC.element_to_be_clickable((By.ID, "login")))
            loginBtn.click()
            print("登录信息已提交。")
        except:
            print("未检测到登录页面元素或已登录。")
            pass

        # 获取当前月份的所有工作日
        print("\n=== 获取当前月份工作日 ===")
        workdays = get_current_month_workdays()
        print(f"当前月份共有 {len(workdays)} 个工作日: {[str(d) for d in workdays]}")
        
        # 一次性设置整个月的日期范围
        print("\n=== 设置整个月的申请期间 ===")
        from datetime import datetime, timedelta
        current_date = datetime.now()
        start_date = current_date.replace(day=1)  # 当月1号
        # 获取当月最后一天
        if current_date.month == 12:
            end_date = current_date.replace(year=current_date.year + 1, month=1, day=1) - timedelta(days=1)
        else:
            end_date = current_date.replace(month=current_date.month + 1, day=1) - timedelta(days=1)
        
        print(f"设置申请期间: {start_date.strftime('%Y/%m/%d')} 至 {end_date.strftime('%Y/%m/%d')}")
        
        # 设置日期范围并提交
        if set_date_range(driver, wait, start_date, end_date):
            print("✓ 日期范围设置成功")
            
            # 点击提交按钮
            take_screenshot(driver, f"before_submit_monthly.png")
            print("查找并点击提交按钮...")
            
            submit_selectors = [
                "button.cm-p-defaultBtn.tm-af-actionBtn.js-submitInputLabor",
                "button[title='申請']",
                "button.js-submitInputLabor",
                ".js-submitInputLabor"
            ]
            
            submit_clicked = False
            for selector in submit_selectors:
                try:
                    submit_buttons = driver.find_elements(By.CSS_SELECTOR, selector)
                    if submit_buttons:
                        submit_button = submit_buttons[0]
                        driver.execute_script("arguments[0].click();", submit_button)
                        print(f"✓ 使用选择器 '{selector}' 点击提交按钮成功")
                        submit_clicked = True
                        break
                except Exception as e:
                    continue
            
            if submit_clicked:
                # 等待页面加载
                import time
                time.sleep(5)
                
                # 检查并处理错误对话框
                handle_error_dialog(driver, wait)
                
                # 等待表格加载完成
                time.sleep(3)
                take_screenshot(driver, "monthly_table_loaded.png")
                
                print("\n=== 开始批量填写考勤数据 ===")
                
                # 一次性批量处理所有工作日的考勤数据
                try:
                    filled_count = fill_all_attendance_data(driver, workdays)
                    success_count = min(filled_count['勤務体系'], filled_count['出勤时间'], filled_count['退出时间'])
                    print(f"✓ 批量考勤数据填写完成")
                    
                except Exception as e:
                    print(f"❌ 批量考勤数据填写异常: {e}")
                    success_count = 0
                    take_screenshot(driver, "batch_filling_error.png")
            else:
                print("❌ 未找到提交按钮")
        else:
            print("❌ 日期范围设置失败")
        
        # 输出最终结果
        print(f"\n{'='*60}")
        print("=== 批量填写完成 ===")
        print(f"总工作日: {len(workdays)}")
        if 'success_count' in locals():
            print(f"成功处理: {success_count} 个工作日")
            if 'filled_count' in locals():
                print(f"勤務体系填写: {filled_count['勤務体系']} 个")
                print(f"出勤时间填写: {filled_count['出勤时间']} 个")
                print(f"退出时间填写: {filled_count['退出时间']} 个")
        else:
            print("未能执行批量填写操作")
        print(f"{'='*60}")
        
    except Exception as e:
        print(f"主程序执行出错: {e}")
        import traceback
        traceback.print_exc()
        
finally:
    if driver:
        driver.quit()
        print("浏览器已关闭")