# 책갈피 툴 – TXT를 EPUB으로

[English](README.en.md) · [中文](README.zh-CN.md) · [日本語](README.ja.md)

텍스트 파일(.txt) 소설을 리디페이퍼·크레마·킨들에서 읽을 수 있는 EPUB으로 바꿉니다. 인코딩(EUC-KR·CP949·UTF-8·UTF-16)을 자동으로 잡고, 챕터를 자동으로 나눕니다. 회차마다 나뉜 TXT 여러 개를 책 한 권으로 합칠 수도 있습니다. 서버 없음(새 버전 확인만 예외, 끌 수 있음), 설치 없음, 원본 무수정.

![전후 비교](assets/before_after.png)

## 다운로드

- **실행 파일**: [Releases](https://github.com/microhan1/txt-to-epub/releases)에서 `txt-to-epub.exe`를 받아 더블클릭. 설치 없이 바로 실행됩니다. 서명되지 않은 파일이라 SmartScreen 경고가 뜨면 "추가 정보 → 실행"을 누르세요.
- **소스 실행**:

```bash
pip install -r requirements.txt
python main.py
```

## 사용법

1. TXT 파일을 창에 끌어다 놓습니다. 인코딩이 감지되고 앞부분 미리보기가 뜹니다. 글자가 깨져 보이면 그 자리에서 인코딩을 바꿉니다.
2. 감지된 챕터 목록을 확인합니다. 잘못 잡힌 항목은 체크를 끄고, 빠진 곳은 줄 번호로 추가합니다.
3. 제목·저자·본문 언어·표지·스타일을 정하고 **변환**을 누르면 원본 옆에 `<원본명>.epub`이 만들어집니다.

명령줄로도 쓸 수 있습니다.

```bash
python main.py novel.txt --encoding auto --chapter-pattern "^제\d+장" --title "제목" --author "저자" --lang ko --cover cover.jpg
```

`python main.py --help`가 OS 언어(한국어 · English · 中文 · 日本語)로 옵션을 보여줍니다. `--lang`은 본문 언어(EPUB의 `dc:language`), 화면 언어는 `--ui-lang`입니다.

## 여러 TXT를 책 한 권으로

회차마다 파일 하나로 나뉜 웹소설 폴더를 책 한 권으로 만듭니다. 폴더(또는 파일 여러 개)를 끌어다 놓고 파일 목록 아래의 **한 권으로**를 고르면, 파일 하나가 챕터 하나가 되는 EPUB 한 개가 나옵니다. **파일마다 EPUB**(기본)은 지금까지와 같습니다.

- **순서**: 파일명의 숫자를 수로 읽어 `2화`가 `10화`보다 앞에 옵니다. ▲ ▼(또는 Alt+↑↓)로 바꿉니다.
- **챕터 제목**: 파일명에서 모든 파일에 같은 부분(시리즈 이름)을 뺀 나머지입니다(`나혼자만레벨업_001화_각성.txt` → `001화 각성`). 파일의 첫 줄이 그 제목이거나 `제1화`처럼 챕터 제목 형태이면 그 줄을 제목으로 쓰고 본문에는 두 번 넣지 않습니다. 2단계 목록에서 제목을 두 번 누르면 고칠 수 있고, 체크를 끄면 그 파일은 뺍니다.
- **책 제목**: 폴더 하나를 넣었으면 폴더 이름, 파일들을 넣었으면 파일명의 같은 부분이 기본값입니다. 결과는 첫 파일의 폴더에 `<책 제목>.epub`으로 저장됩니다.
- 인코딩은 파일마다 따로 감지합니다(EUC-KR 회차와 UTF-8 회차가 섞여 있어도 됩니다). 파일 안의 챕터 패턴은 이 방식에서는 적용하지 않습니다(파일 하나 = 챕터 하나).

![한 권으로](assets/one_book.png)

*그림: 회차 파일 10개를 넣고 **한 권으로**를 고른 화면. 2단계 「챕터」에 파일이 챕터 순서대로 보입니다.*

명령줄에서는 `--merge`입니다. `--output`을 생략하면 첫 파일 폴더에 `<제목>.epub`으로 저장합니다.

```bash
python main.py 소설폴더 --merge --title "제목" --author "저자" --output "제목.epub"
```

## 저장 형식: EPUB 2와 EPUB 3

기본은 EPUB 2입니다. 화면 「3. 책 정보·표지·스타일」의 **저장 형식**에서 EPUB 3으로 바꿀 수 있고, 고른 값은 다음 실행에도 기억합니다. 명령줄에서는 `--epub3`(또는 `--epub-version 3`)입니다.

- **EPUB 2**(기본): OPF 2.0과 toc.ncx 목차로 만든 파일입니다. 유페이퍼는 EPUB 2만 받으니, 유페이퍼에 등록할 파일은 EPUB 2로 저장하세요.
- **EPUB 3**: OPF 3.0, `nav.xhtml` 목차, XHTML5 문서로 만든 파일입니다. 오래된 전자책 단말기를 위해 `toc.ncx`도 함께 넣습니다. 두 목차는 같은 챕터 목록에서 만들어 항목이 같습니다.

```bash
python main.py novel.txt --epub3
```

두 형식 모두 epubcheck 5.4.0에서 오류 없이 통과하는 것을 확인했습니다. 챕터 나누기, 문단 처리, 표지, 스타일은 형식과 관계없이 같습니다.

## 챕터 패턴 예시

앞뒤 공백을 뺀 줄이 패턴으로 **시작**하고 80자 이하이면 챕터 제목으로 봅니다. 그래서 `제1장 떠나며`처럼 제목 뒤에 부제가 붙어도 잡히지만, 본문 문장이 `프롤로그`나 `1. `로 시작하면 챕터로 잘못 잡힐 수 있습니다. 그런 항목은 목록에서 체크를 끄면 앞 챕터 본문으로 이어집니다. 기본 패턴이 아래를 모두 잡고, 정규식을 직접 넣을 수도 있습니다. 패턴 목록은 `patterns.json`에 있습니다.

| 언어 | 예시 |
|---|---|
| 한국어 | `제1장 시작`, `12화` |
| English | `Chapter 7`, `CHAPTER XII. The Pool of Tears` |
| 中文 | `第3章`, `第十二回` |
| 日本語 | `第3話 帰郷`, `プロローグ` |

## 새 버전 확인

실행할 때 새 버전이 있는지 확인하려고 도구 이름(`txttoepub`)과 버전만 책갈피 서버(chaekgalpi.co.kr)에 보냅니다. 파일은 보내지 않고, 하루 한 번만 확인하며, 설정에서 끌 수 있습니다(위쪽 **새 버전 확인** 체크). 확인은 창이 뜬 뒤 백그라운드에서 하고, 연결이 안 되면 아무것도 표시하지 않습니다.

새 버전이 있으면 창 아래에 한 줄 알림이 나옵니다. **업데이트**를 누르면 책갈피 툴 페이지가 열리고, **다음에**를 누르면 그 버전은 다시 알리지 않습니다(더 새 버전이 나오면 다시 알림). 자동으로 내려받거나 바꾸지 않습니다.

![새 버전 알림 줄](assets/update_notice.png)

*그림: 알림 줄 화면. 서버 응답을 가짜(새 버전 0.2.0)로 넣어 띄운 시험 화면입니다.*

## 의견·제안 보내기

써 보신 소감이나 안 되는 것·불편한 것·바라는 기능은 프로그램 위쪽의 **의견·제안 보내기** 또는 [https://chaekgalpi.co.kr/tools/txttoepub#feedback](https://chaekgalpi.co.kr/tools/txttoepub#feedback)에서 로그인 없이 보낼 수 있습니다. 프로그램은 브라우저로 그 페이지를 열기만 하고 아무것도 보내지 않습니다. [GitHub Issues](https://github.com/microhan1/txt-to-epub/issues)도 그대로 받습니다.

변환을 세 번째 마친 뒤부터는 상태 줄 아래에 「도움이 됐나요?」 한 줄과 단추 두 개가 붙습니다. 둘 중 하나를 한 번 누르면 다시 나오지 않습니다. 설정 파일에는 변환 횟수와 끔 표시만 남깁니다.

![의견·제안 보내기 링크](assets/feedback_link.png)

*그림: 창 위쪽 오른편의 「의견·제안 보내기」 링크.*

## 하지 않는 것

- MOBI와 AZW3는 만들지 않습니다. EPUB은 2(기본)와 3만 만듭니다.
- 맞춤법·오타 교정, 문장 수정은 하지 않습니다.
- 이미지가 섞인 문서(HTML, DOCX)는 대상이 아닙니다.
- DRM 해제나 웹소설 수집 기능은 없습니다.
- 새 버전을 자동으로 내려받거나 바꾸지 않습니다.

## 시리즈

- 책갈피 툴: [스캔 PDF 보정 (scan-pdf-cleanup)](https://github.com/microhan1/scan-pdf-cleanup) · [여백 자르기 (TrimPDF)](https://github.com/microhan1/TrimPDF) · [두쪽 나누기 (spread-split)](https://github.com/microhan1/spread-split) · [목차 책갈피 넣기 (pdf-toc-add)](https://github.com/microhan1/pdf-toc-add)
- [책갈피 라이브러리](https://chaekgalpi.co.kr/tools/txttoepub?utm_source=github&utm_medium=referral&utm_campaign=tool_cta&utm_content=txttoepub) — 읽은 책과 독서록을 기록하는 웹 서비스. 정리한 책을 다 읽으면 한 줄 남겨 보세요.

## 라이선스

MIT. [LICENSE](LICENSE) 참조.

배포하는 exe에는 Python, Tcl/Tk 등 제3자 구성 요소가 함께 들어 있습니다. 구성 요소와 라이선스 전문은 [THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt)에 있습니다.
