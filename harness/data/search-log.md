# 논문 검색과 선별 기록

검색일은 2026년 12월 26일이다. 2023년 이후 출판된 학술지 실증 연구에서 대학생이 직접 쓴 초안에 생성형 AI 피드백을 받고 글의 질이나 수정 행동을 측정했는지 확인했다. 영어 출판을 우선하되, 일반 대학 글쓰기 맥락을 보완하는 한국어 논문도 검토했다. 비교 설계, 실제 수정 과정 또는 결과, 공개 근거 접근성을 고려해 12편을 골랐다.

## 검색처와 검색식

| 검색처 | 검색식 및 범위 | 확인한 건수 |
| --- | --- | --- |
| OpenAlex | `("generative AI" OR "ChatGPT" OR "GPT-4") AND ("writing feedback" OR "essay revision") AND (university OR college OR undergraduate)`. 제목·초록, 2023–2026년, 학술지 논문 | 검색 69건 중 관련도순 24건의 제목·DOI 확인 |
| OpenAlex | `("generative AI" OR "ChatGPT") AND feedback AND ("first-year composition" OR "first language writing" OR "college writing")`. 동일 기간·필드·자료 유형 | 검색 8건 중 8건의 제목·DOI 확인 |
| ERIC | `"chatgpt" "feedback" "writing" "revision" college draft site:eric.ed.gov` 웹 검색 및 철회 공지에서 선행 연구 제목·DOI 추적 | 신규 포함 1편, EJ1449367 |
| KCI | `대학 글쓰기 생성형 AI 피드백 고쳐쓰기 한국어 대학생 챗GPT 수정 양상 site:kci.go.kr`, `대학생 생성형 AI 피드백 한국어 모국어 글쓰기 초고 수정 논문 챗GPT site:kci.go.kr`, 관련 논문의 인용과 정확한 제목 확인 | 신규 포함 2편, ART003376124 및 ART003242127 |
| 출판사·대학 저장소 | 기존 및 신규 후보의 제목·DOI 일치 여부, 초록·공개 원문 접근, 철회 기록 확인 | 개별 후보의 링크와 예외를 아래에 기록 |

OpenAlex에서 확인한 32건은 서로 다른 DOI였고, 기존 20편과 겹치는 4건을 새 후보 계산에서 제외했다. ERIC·KCI 사이트 한정 웹 검색과 인용 추적은 보완 검색으로, 전체 적중 건수는 집계하지 않았다. 기존 후보 20편과, 보완 검색에서 발견해 선정 기준을 확인한 신규 논문 3편을 `papers.json`에 유지했다. 이 목록 23편에서 12편을 포함으로, 10편을 이번 선정에서 제외로, 1편(`10.1016/j.system.2025.103837`)을 확인 필요로 기록했다(2026. 12. 27. 편수 표기 정정). 제외에는 관련성이나 비교 설계에서 우선순위가 낮은 적격 후보도 있으며, 행별 이유는 `selection_reason`에서 확인할 수 있다. DOI는 URL 접두어와 대소문자를 정규화해 비교했고, ERIC 번호가 있는 행은 함께 대조했다.

## 신규 포함 및 주요 제외

- Chan 등, 2024. 대학생 918명의 에세이 수정 무작위 비교. DOI [10.30935/cedtech/15607](https://doi.org/10.30935/cedtech/15607), [ERIC EJ1449367](https://eric.ed.gov/?id=EJ1449367), [공개 원문](https://files.eric.ed.gov/fulltext/EJ1449367.pdf).
- 이재성, 2026. 대학생 39명의 GPT-4 피드백 수용과 수정 전후 오류. DOI `10.23115/jlaeri.2026.11.02.187.`의 마지막 마침표는 KCI 서지에 포함된다. [KCI 초록](https://kci.go.kr/kciportal/landing/article.kci?arti_id=ART003376124).
- 주민재, 2025. 대학 글쓰기 참여자 50명의 ChatGPT-4o 챗봇 피드백과 보고서 수정. DOI `10.37736/kjlr.2025.08.16.4.07`. [KCI 초록](https://kci.go.kr/kciportal/ci/sereArticleSearch/ciSereArtiView.kci?artiId=ART003242127).
- `10.1016/j.caeo.2025.100249`는 Chan 등(2024)의 연구와 상당 부분 중복되어 철회했다는 출판사 공지가 있다. 독립 연구 건수에서 제외했다. [출판사 철회 공지](https://www.sciencedirect.com/science/article/pii/S2666557325000084).
- `10.1016/j.compcom.2025.102923`은 수정 활동을 실시했으나 주요 평가가 설문과 성찰 에세이로, 글의 질 변화나 수정 행동을 직접 측정하는 연구를 우선했다. [출판사 초록](https://www.sciencedirect.com/science/article/pii/S8755461525000106).
- `10.1016/j.system.2025.103837`은 대학 저장소에서 DOI와 서지 정보를 확인했다. 공개 초록이나 원문을 열어 선정 기준을 확인하지 못해 포함하지 않고 확인 필요로 두었다. [TED University 서지](https://avesis.tedu.edu.tr/yayin/d4f08348-aebc-4f07-9055-c529227fbbea/exploring-second-language-writers-engagement-with-chatgpt-feedback-revision-behaviors-and-perceptions).

## 링크와 확인 수준

포함 12편의 공개 초록 또는 본문 페이지를 열었다. 최초 직접 열기가 실패한 경우 출판사 PDF 검색 결과를 다시 열었다. Shi 등의 `10.1080/09588221.2025.2454541`은 2025년 온라인 선출판을 `year`에 사용했고, 2026년 권호 수록을 `publication_note`에 기록했다. 출판사 PDF의 연구절차와 그림 1에서 학생이 직접 쓴 글을 ChatGPT 피드백을 받아 수정하는 절차를 확인했다. [출판사 공개 PDF](https://www.tandfonline.com/doi/pdf/10.1080/09588221.2025.2454541#page=6). 근거표의 결과 출처가 초록에 한정된 경우 `초록만 확인`으로 표기한다.
