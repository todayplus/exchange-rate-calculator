"""한국수출입은행 현재환율 API → data/kexim.json

GitHub Actions에서 평일마다 실행됩니다. 인증키는 저장소 Secrets의 KEXIM_API_KEY에 넣습니다.
수출입은행은 영업일 오전 11시 전후에 그날 환율을 고시합니다. 휴일·11시 이전에는 빈 목록이 오므로
최근 영업일까지 거슬러 올라가 가장 최근 고시분을 저장합니다.
"""
import datetime as dt
import http.cookiejar
import json
import os
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request

API = os.environ.get("KEXIM_API_URL", "https://oapi.koreaexim.go.kr/site/program/financial/exchangeJSON")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "kexim.json")
KST = dt.timezone(dt.timedelta(hours=9))
RESULT_MSG = {2: "DATA 코드 오류", 3: "인증키 오류 (KEXIM_API_KEY 확인)", 4: "일일 호출 한도 초과"}


def num(v):
    try:
        return float(str(v).replace(",", "").strip())
    except ValueError:
        return None


def get_json(url, insecure=False):
    ctx = ssl.create_default_context()
    if insecure:
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
    # 수출입은행 서버는 쿠키를 붙여 리다이렉트하는 경우가 있어 쿠키 저장소를 씁니다.
    opener = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()),
        urllib.request.HTTPSHandler(context=ctx),
    )
    opener.addheaders = [("User-Agent", "Mozilla/5.0 (fx-calculator; GitHub Actions)")]
    with opener.open(url, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch_day(key, day):
    url = API + "?" + urllib.parse.urlencode({"authkey": key, "searchdate": day.strftime("%Y%m%d"), "data": "AP01"})
    try:
        return get_json(url)
    except urllib.error.URLError as e:
        if isinstance(getattr(e, "reason", None), ssl.SSLError):
            # 서버 인증서 체인이 불완전해 검증에 실패하는 일이 알려져 있습니다.
            # 공개 환율 조회에 한해 검증 없이 한 번 더 시도합니다.
            print(f"::warning::TLS 인증서 검증 실패({e.reason}) — 검증 없이 다시 시도합니다.")
            return get_json(url, insecure=True)
        raise


def parse(rows):
    rates = {}
    for row in rows:
        raw = str(row.get("cur_unit", "")).strip()          # 예: "USD", "JPY(100)"
        code = raw.split("(")[0].strip().upper()
        unit = int(raw.split("(")[1].rstrip(")")) if "(" in raw else 1
        base = num(row.get("deal_bas_r"))
        if not code or code == "KRW" or not base:
            continue
        rates[code] = {
            "unit": unit,
            "name": str(row.get("cur_nm", "")).strip(),
            "base": base,                       # 매매기준율
            "tts": num(row.get("tts")),         # 전신환 매도율 (송금 보낼 때)
            "ttb": num(row.get("ttb")),         # 전신환 매입률 (송금 받을 때)
        }
    return rates


def main():
    key = os.environ.get("KEXIM_API_KEY", "").strip()
    if not key:
        print("::error::KEXIM_API_KEY 시크릿이 없습니다. 저장소 Settings → Secrets and variables → Actions에 추가하세요.")
        sys.exit(1)

    today = dt.datetime.now(KST).date()
    for back in range(0, 12):
        day = today - dt.timedelta(days=back)
        if day.weekday() >= 5:
            continue
        rows = fetch_day(key, day)
        if not isinstance(rows, list):
            print(f"::error::예상하지 못한 응답: {str(rows)[:200]}")
            sys.exit(1)
        if not rows:
            print(f"{day}: 고시 없음 (휴일이거나 11시 이전)")
            continue
        result = rows[0].get("result")
        if result != 1:
            print(f"::error::수출입은행 API 오류 result={result} ({RESULT_MSG.get(result, '알 수 없음')})")
            sys.exit(1)
        rates = parse(rows)
        if "USD" not in rates:
            print("::error::USD 환율이 없는 응답입니다.")
            sys.exit(1)

        old = None
        if os.path.exists(OUT):
            try:
                with open(OUT, encoding="utf-8") as f:
                    old = json.load(f)
            except (OSError, ValueError):
                old = None
        if old and old.get("date") == day.isoformat() and old.get("rates") == rates:
            print(f"{day}: 이미 저장된 고시와 같습니다 — 변경 없음")
            return

        data = {
            "source": "한국수출입은행",
            "date": day.isoformat(),
            "fetchedAt": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "rates": rates,
        }
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
            f.write("\n")
        usd = rates["USD"]
        print(f"{day} 고시 저장: {len(rates)}개 통화, USD 매매기준율 {usd['base']:,} / 보낼 때 {usd['tts']} / 받을 때 {usd['ttb']}")
        return

    print("::warning::최근 영업일 고시를 찾지 못했습니다. 기존 파일을 유지합니다.")


if __name__ == "__main__":
    main()
