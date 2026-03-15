#!/usr/bin/env python3
"""
灵码平台数据爬虫 - TONGYI
用于从aidacc.asiainfo.com.cn爬取代码产出数据
"""

import json
import time
import csv
from datetime import datetime
from playwright.sync_api import sync_playwright

# Configuration
CONFIG_FILE = "config.json"
OUTPUT_FILE = "lingma_data.csv"
DELAY_BETWEEN_REQUESTS = 2

def load_config():
    """Load configuration from config.json"""
    with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)

def setup_browser(page):
    """Setup browser page with appropriate settings"""
    # Navigate to the page
    page.goto("https://aidacc.asiainfo.com.cn:10081/TONGYI/index.html")
    page.wait_for_load_state("networkidle")
    print("Page loaded successfully")
    time.sleep(2)

def set_date_filter(page, start_date, end_date):
    """Set date filter on the page"""
    print(f"Setting date filter: {start_date} to {end_date}")
    
    # Try to find and fill the date inputs
    try:
        # Execute JavaScript to set date values directly
        page.evaluate(f"""
            const inputs = document.querySelectorAll('input');
            if (inputs[1]) {{ inputs[1].value = '{start_date}'; }}
            if (inputs[2]) {{ inputs[2].value = '{end_date}'; }}
        """)
        print("Date values set via JavaScript")
        time.sleep(1)
        
        # Click search button
        page.click('button:has-text("查询")')
        print("Clicked search button")
        time.sleep(3)
        
    except Exception as e:
        print(f"Error setting date filter: {e}")

def extract_table_data(page):
    """Extract data from the table"""
    print("Extracting table data...")
    
    # Get all table rows
    data = page.evaluate("""
        () => {
            const rows = document.querySelectorAll('table tbody tr');
            const result = [];
            rows.forEach(row => {
                const cells = row.querySelectorAll('td');
                if (cells.length >= 6) {
                    result.push({
                        rank: cells[0].textContent.trim(),
                        name: cells[1].textContent.trim(),
                        dept: cells[2].textContent.trim(),
                        changes: cells[3].textContent.trim(),
                        adopted: cells[4].textContent.trim(),
                        rate: cells[5].textContent.trim(),
                        code_completion_changes: cells[6] ? cells[6].textContent.trim() : '0',
                        code_completion_adopted: cells[7] ? cells[7].textContent.trim() : '0',
                        code_completion_rate: cells[8] ? cells[8].textContent.trim() : '0',
                        qa_count: cells[9] ? cells[9].textContent.trim() : '0'
                    });
                }
            });
            return result;
        }
    """)
    
    return data

def filter_by_department(data, dept_keyword):
    """Filter data by department keyword"""
    print(f"Filtering by department: {dept_keyword}")
    filtered = [row for row in data if dept_keyword in row.get('dept', '')]
    return filtered

def save_to_csv(data, filename):
    """Save data to CSV file"""
    if not data:
        print("No data to save!")
        return False
    
    fieldnames = [
        '排名', '姓名', '部门', '总代码变更行数', '总代码采纳行数',
        '总代码变更采纳率', '代码补全变更行数', '代码补全采纳行数',
        '代码补全采纳率', '问答次数'
    ]
    
    with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        
        for row in data:
            writer.writerow({
                '排名': row.get('rank', ''),
                '姓名': row.get('name', ''),
                '部门': row.get('dept', ''),
                '总代码变更行数': row.get('changes', ''),
                '总代码采纳行数': row.get('adopted', ''),
                '总代码变更采纳率': row.get('rate', ''),
                '代码补全变更行数': row.get('code_completion_changes', ''),
                '代码补全采纳行数': row.get('code_completion_adopted', ''),
                '代码补全采纳率': row.get('code_completion_rate', ''),
                '问答次数': row.get('qa_count', '')
            })
    
    print(f"Data saved to {filename}")
    return True

def generate_quality_report(data, filename):
    """Generate data quality report"""
    report = f"""数据质量报告
──────────────────
爬取时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
数据来源: https://aidacc.asiainfo.com.cn:10081/TONGYI/index.html
总记录数: {len(data)}
部门筛选: 结算产品部

字段完整性:
- 姓名: {sum(1 for r in data if r.get('name'))} / {len(data)}
- 部门: {sum(1 for r in data if r.get('dept'))} / {len(data)}
- 代码变更行数: {sum(1 for r in data if r.get('changes'))} / {len(data)}
"""
    
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(report)
    return True

def main():
    """Main function"""
    print("=" * 50)
    print("灵码平台数据爬虫启动")
    print("=" * 50)
    
    # Load configuration
    config = load_config()
    print(f"Target: {config['target_url']}")
    print(f"Team: {config['team_filter']}")
    print(f"Date: {config['date_start']} to {config['date_end']}")
    
    with sync_playwright() as p:
        # Launch browser
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        
        # Setup
        setup_browser(page)
        
        # Set date filter
        set_date_filter(page, config['date_start'], config['date_end'])
        
        # Extract data
        all_data = extract_table_data(page)
        print(f"Total rows extracted: {len(all_data)}")
        
        # Filter by department
        filtered_data = filter_by_department(all_data, config['team_filter'])
        print(f"Filtered rows (结算产品部): {len(filtered_data)}")
        
        # Sort by code changes (descending)
        def sort_key(row):
            try:
                return int(row.get('changes', 0).replace(',', ''))
            except:
                return 0
        
        filtered_data.sort(key=sort_key, reverse=True)
        
        # Add rank
        for i, row in enumerate(filtered_data, 1):
            row['rank'] = str(i)
        
        # Save to CSV
        save_to_csv(filtered_data, OUTPUT_FILE)
        
        # Generate quality report
        generate_quality_report(filtered_data, "data-quality-report.md")
        
        # Close browser
        browser.close()
    
    print("=" * 50)
    print("爬取完成!")
    print("=" * 50)
    
    # Print summary
    print("\n📊 结算产品部代码产出排名 (3月10日):")
    print("-" * 60)
    for i, row in enumerate(filtered_data[:10], 1):
        print(f"{i}. {row['name']} - {row['changes']}行 ({row['rate']})")
    
    return filtered_data

if __name__ == "__main__":
    main()
