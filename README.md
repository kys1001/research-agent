# 연구 에이전트

"생성형 AI 피드백은 대학생의 글쓰기에 어떤 영향을 주는가?"에 논문 근거로 답하는 교육용 웹앱입니다.

- 웹페이지: https://kys1001.github.io/research-agent/
- 만든 방법: Codex에 계획, 규칙, 기록, 논문 검색 도구, 담당 에이전트, 결론 심의, 검증 스크립트를 차례로 붙였습니다.

## 폴더

| 위치 | 내용 |
| --- | --- |
| `index.html`, `app.js`, `data.js` | 웹앱. 내려받아 `index.html`을 열어도 됩니다 |
| `harness/AGENTS.md`, `PLAN.md`, `MEMORY.md` | 작업 규칙, 계획, 결정 기록 |
| `harness/.codex/agents` | 검색, 정리, 검증 담당 |
| `harness/.agents/skills` | 근거표 작성, 결론 심의 스킬 |
| `harness/data`, `council`, `scripts` | 근거표, 검증 결과, 심의 기록, 검증 스크립트 |

## 알아 둘 점

- 2026년 12월 26일에 찾은 논문을 AI가 정리했습니다. 포함한 12편의 결과는 공개 초록에서 가져왔고 본문과 대조하지 않았습니다. 5번 논문은 고를 때 본문의 연구 절차도 확인했습니다.
- 논문 초록 전문은 싣지 않았습니다. DOI 링크에서 확인합니다.
- 논문 검색은 ERIC 공개 API를 사용합니다. 키와 개인정보가 필요하지 않습니다.
- 화면은 [getdesign.md의 에어비앤비 분석본](https://getdesign.md/airbnb/design-md)을 참고했습니다. 에어비앤비와 관련이 없으며 로고, 사진, 전용 글꼴을 쓰지 않았습니다.
- 결론 심의 절차는 [karpathy/llm-council](https://github.com/karpathy/llm-council)의 3단계 아이디어를 참고해 새로 썼습니다.
