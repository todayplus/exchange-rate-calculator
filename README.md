# 환율계산기

설치 없이 브라우저에서 바로 쓰는 환율계산기입니다. GitHub Pages에 올리면 바로 공개되며, 한국수출입은행 고시 환율(매매기준율·송금 보낼 때·받을 때)도 무료로 연결할 수 있습니다.

## 주요 기능

- **두 가지 환율 기준**
  - 국제 시장: 무료 공개 API의 시장 기준값(하루 1회 갱신). 160여 개 통화.
  - 은행 고시: 한국수출입은행이 영업일 11시 전후에 고시하는 환율. 매매기준율·송금 보낼 때(전신환매도율)·송금 받을 때(전신환매입률) 중 골라 계산합니다.
- **양방향 계산**: 위·아래 어느 칸에 입력해도 반대쪽이 자동 계산됩니다.
- **사칙연산 입력**: `1200+350`, `(500+80)*3`처럼 입력하면 계산 결과로 환산합니다.
- **통화 검색 선택**: 코드·한글명·영문명으로 검색합니다(예: `엔`, `usd`, `유로`).
- **여러 통화로 보기**: 입력 금액을 여러 통화로 한 번에 환산하고, 목록을 편집할 수 있습니다.
- **환율 추이 차트**: 1개월·3개월·1년 추이와 기간 최고·최저·변동률.
- **결과 복사**: 적용 환율·기준(예: 송금 보낼 때)·고시일·출처가 들어간 문장으로 복사합니다.
- **국내 표기 관행**: 엔·동·루피아는 100단위, 원화는 1,000원 단위로 표시합니다.
- **앱 설치(PWA)**: PC·휴대폰에 앱처럼 설치하고, 인터넷이 끊겨도 마지막 환율로 계산합니다.
- **반응형·다크 모드**

## 파일 구성

```
index.html                         앱 본체
manifest.webmanifest               앱 설치 정보 (이름·아이콘·색)
sw.js                              오프라인 실행용 서비스 워커
icons/                             앱 아이콘 (192·512·마스커블·iPhone용)
README.md                          이 문서
scripts/fetch_kexim.py             수출입은행 환율을 받아 data/kexim.json으로 저장
.github/workflows/kexim-rates.yml  평일마다 위 스크립트를 실행하는 GitHub Actions
data/kexim.json                    (자동 생성) 최근 고시 환율
```

## 1. GitHub Pages 배포

1. GitHub에서 새 저장소를 만듭니다(예: `fx-calculator`).
2. 압축을 푼 파일을 **폴더 구조 그대로** 저장소 최상위에 올립니다. `.github` 폴더는 이름이 점으로 시작해 탐색기에서 숨겨질 수 있습니다. 업로드가 안 되면 GitHub 웹에서 *Add file → Create new file*을 누르고 파일 이름 칸에 `.github/workflows/kexim-rates.yml`을 입력한 뒤 내용을 붙여 넣으세요.
3. **Settings → Pages**에서 Source를 `Deploy from a branch`, Branch를 `main` / `/ (root)`로 지정합니다.
4. 1~2분 뒤 `https://<계정>.github.io/fx-calculator/`에서 열립니다.

여기까지만 해도 ‘국제 시장’ 기준으로 바로 사용할 수 있습니다.

## 앱으로 설치하기 (PWA)

- **PC (웨일·크롬·엣지)**: 사이트 오른쪽 위 **앱 설치** 버튼을 누르거나, 주소창 오른쪽의 설치 아이콘을 누릅니다.
- **안드로이드**: 브라우저 메뉴에서 **앱 설치** 또는 **홈 화면에 추가**.
- **아이폰·아이패드 (Safari)**: 공유 버튼 → **홈 화면에 추가**.

설치하면 별도 창으로 열리고, 인터넷이 끊겨도 화면과 마지막으로 받은 환율로 계산할 수 있습니다(추이 차트는 연결이 필요합니다).
파일을 고쳐 올린 뒤 설치된 앱에 바로 반영되지 않으면 `sw.js` 맨 위의 `VERSION` 값을 바꿔서 함께 올리세요.

## 2. 수출입은행 환율 연결 (무료, 인증키 필요)

수출입은행 API는 브라우저에서 직접 부를 수 없고(CORS), 인증키가 공개되면 안 됩니다. 그래서 GitHub Actions가 서버 쪽에서 환율을 받아 `data/kexim.json`으로 저장하고, 앱은 같은 저장소의 이 파일을 읽습니다.

1. **인증키 발급**: [한국수출입은행 Open API 안내](https://www.koreaexim.go.kr/ir/HPHKIR020M01?apino=2&viewtype=C&searchselect=&searchword=) 페이지에서 환율 API 인증키를 신청합니다(무료·자동 승인, PC에서 신청). 공공데이터포털 소개 페이지: <https://www.data.go.kr/data/3068846/openapi.do>
2. **키 등록**: 저장소 **Settings → Secrets and variables → Actions → New repository secret**  
   Name: `KEXIM_API_KEY` / Secret: 발급받은 인증키
3. **첫 실행**: 저장소 **Actions** 탭 → `수출입은행 환율 수집` → **Run workflow**. 성공하면 `data/kexim.json`이 생기고, 앱의 ‘은행 고시’ 버튼이 켜집니다.
4. 이후 평일 11:25·15:25(한국 시간)에 자동으로 갱신되고, 고시가 바뀐 날만 커밋됩니다.

문제 해결

- `인증키 오류`: Secret 이름(`KEXIM_API_KEY`)과 키 값을 다시 확인하세요.
- `git push` 권한 오류: **Settings → Actions → General → Workflow permissions**를 *Read and write permissions*로 바꾸세요.
- `TLS 인증서 검증 실패` 경고: 수출입은행 서버의 인증서 문제로 알려진 현상입니다. 스크립트가 이 공개 환율 조회에 한해 검증 없이 한 번 더 시도합니다.
- 수출입은행 고시가 없는 통화(예: 베트남 동, 대만 달러)는 고시 달러 환율과 시장 교차환율로 계산하며, 화면에 ‘시장’ 표시가 붙습니다. 위안화는 수출입은행이 고시하는 CNH(역외 위안) 값을 씁니다.

## 환율 데이터 출처 (모두 무료)

| 용도 | 출처 | 비고 |
|---|---|---|
| 은행 고시 | [한국수출입은행 현재환율 API](https://www.koreaexim.go.kr) | 인증키 필요, 영업일 11시 전후 고시, GitHub Actions로 수집 |
| 국제 시장 (1순위) | [ExchangeRate-API](https://www.exchangerate-api.com) 공개 엔드포인트 | 키 불필요, 하루 1회 갱신, 화면에 출처 링크 표시 필수 |
| 국제 시장 (대체) | [fawazahmed0 Currency API](https://github.com/fawazahmed0/exchange-api) | 키 불필요, jsDelivr → Cloudflare 순서로 시도 |
| 추이 차트 | [Frankfurter](https://frankfurter.dev) | 키 불필요, 중앙은행 고시 기준(영업일) |

- 국제 시장 환율은 한 번 받으면 1시간 동안 다시 요청하지 않습니다.
- 화면 하단의 출처 링크(ExchangeRate-API 이용 조건)는 지우지 마세요.
- `index.html`을 PC에서 파일로 직접 열면 `data/kexim.json`을 읽지 못해 ‘은행 고시’가 꺼져 있습니다. GitHub Pages 주소에서는 정상 동작합니다.

## 참고

표시 환율은 참고용입니다. 거래 은행이 실제로 적용하는 환율·우대율·수수료와 차이가 있을 수 있으니 송금·정산 전에는 거래 은행 환율을 확인하세요.
