from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(
        channel="chrome",
        headless=False
    )

    page = browser.new_page()

    page.on(
        "requestfailed",
        lambda req: print(req.url, req.failure)
    )

    try:
        response = page.goto(
            "https://deepwoken.co/builder",
            wait_until="domcontentloaded",
            timeout=30000
        )

        print("Status:", response.status)
        print("URL:", page.url)
        print("Titulo:", page.title())

    except Exception as e:
        print("Erro original:", repr(e))

    input("Pressione Enter para fechar...")
    browser.close()