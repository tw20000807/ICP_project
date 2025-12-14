import gradio as gr
import json
import requests
import bisect
import random
import cloudscraper
from google import genai
from bs4 import BeautifulSoup

gemini_api_key = "AIzaSyBGhSlkxFWoclZunH-GGCwXlaNH_Vr3d08"
# pip install google-genai
# pip install gradio
# pip install requests beautifulsoup4
# pip install cloudscraper

data = requests.get("https://codeforces.com/api/problemset.problems").json()["result"]["problems"]

data = [x for x in data if "rating" in x]
data.sort(key = lambda x : x["rating"])
rating = [x["rating"] for x in data]


def find_problem(rat, diff):
    right_idx = bisect.bisect_right(rating, rat + diff)
    left_idx = bisect.bisect_left(rating, rat - diff)
    if(left_idx == right_idx) :
        return "no such problem"
    problem_id = random.randint(left_idx, right_idx - 1)
    problem = data[problem_id]
    contestId = problem["contestId"]
    index = problem["index"]
    return f"https://codeforces.com/contest/{contestId}/problem/{index}"


def get_statement(url) :
    if url == "no such problem" :
        return "no such problem"
    html = url
    if url[:5] =="https" :
        scraper = cloudscraper.create_scraper()
        res = scraper.get(url)
        if res.status_code == 403 :
            return "403"
        else :
            html = res.text
    soup = BeautifulSoup(html, "html.parser")
    statement = soup.find("div", class_="problem-statement")
    for br in statement.find_all("br"):
        br.replace_with("\n")

    for span in statement.find_all("span", class_="tex-span"):
        inner = span.get_text()
        span.replace_with(f"${inner}$")

    for p in statement.find_all("p"):
        inner = p.get_text()
        p.replace_with(f"{inner}\n\n")


    for tag in statement.find_all("div", class_ = ["input-specification", "output-specification", "sample-tests", "note"]) :
        tag.decompose()

    text = statement.get_text()
    text = text.replace("\u2009", " ").replace("\u202f", " ").replace("\xa0", " ")
    text = text.replace("time limit per test", "\ntime limit per test ")
    text = text.replace("memory limit per test", "\nmemory limit per test ")
    text = text.replace("inputstandard inputoutputstandard output", "\n")
    text = text.replace("inputstdinoutputstdout", "\n")

    text = text.replace("$$$", "$")
    text = text.replace("\n", "\n\n")

    print(text)
    return text

def translate(problem_statement) :
    print(problem_statement)
    if problem_statement == "403" :
        return "爬蟲被 Cloudflare 擋下來了，請點入 url 後 Ctrl + U 手動複製 html 到輸入左方 html 的欄位並按下 submmit"
    if problem_statement == "watting" :
        return "沒有獲取到題目敘述"
    if problem_statement == "no such problem" :
        return "沒有符合輸入難度的題目，請修改後重新傳送"
    client = genai.Client(api_key=gemini_api_key)
    response = client.models.generate_content(
        model="gemini-2.5-flash", contents= f"將以下所有的文字翻譯成繁體中文，不需要任何多餘文字 : {problem_statement}"
    )
    return response.text

with gr.Blocks() as main:
    with gr.Row():
        with gr.Column() :
            gr.Markdown("## input")
            inp = [
                gr.Number(label="input you want difficult", value=2000),
                gr.Number(label="± x", value=100)
            ]
            btn = gr.Button("search")
            html = gr.Textbox(label="手動輸入 html")
            btn2 = gr.Button("submmit")

        with gr.Column() :
            gr.Markdown("## url")
            output1 = gr.Markdown("watting")
            gr.Markdown("## problem_statement")
            output2 = gr.Markdown("watting", latex_delimiters=[ {"left": "$", "right": "$", "display": False }])
            gr.Markdown("## problem_translate")
            output3 = gr.Markdown("watting", latex_delimiters=[ {"left": "$", "right": "$", "display": False }])
    btn.click(
        fn=find_problem, inputs=inp, outputs=output1
    ).then(
        fn=get_statement, inputs=output1, outputs=output2
    ).then(
        fn=translate, inputs=output2, outputs=output3
    )

    btn2.click(
        fn=get_statement, inputs=html, outputs=output2
    ).then(
        fn=translate,inputs=output2, outputs=output3
    )
main.launch()
