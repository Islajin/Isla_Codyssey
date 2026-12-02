# B3_2: Git 변경 사항으로 커밋 메시지와 PR 초안 만들기

Python CLI가 현재 Git 프로젝트의 `git status`, `git diff` 결과를 읽고 OpenAI API에 한 번 요청해 한국어 초안을 출력합니다. **커밋·push·PR 생성은 자동으로 하지 않습니다.** 출력 내용을 사람이 검토해 적용합니다.

## 준비

- Python 3.10 이상, Git, OpenAI API 키가 필요합니다.
- 외부 Python 패키지는 필요하지 않습니다.
- Git 저장소 루트는 `Isla_Codyssey`입니다. 명령은 반드시 이 루트에서 실행합니다. CLI 소스는 `B3_2/main.py`에 있습니다.

```bash
cd Isla_Codyssey
export AI_API_KEY="YOUR_API_KEY"
python3 B3_2/main.py --help
```

`AI_API_KEY` 값은 환경변수로만 읽습니다. `B3_2/` 안의 `.env` 파일과 키 파일은 `B3_2/.gitignore`에서 제외합니다. 실제 키를 README나 명령 기록에 적지 마세요.

## 사용법

수정한 파일이 있는 상태에서 실행합니다. `git diff`에 내용이 나오도록 추적 중인 파일을 수정하거나, 새 파일은 `git add -N 파일명`으로 intent-to-add 상태로 만듭니다.

```bash
python3 B3_2/main.py commit --safe-mode
python3 B3_2/main.py pr --safe-mode
```

옵션은 두 명령에 공통으로 적용됩니다.

```bash
python3 B3_2/main.py pr --model gpt-4o-mini --temperature 0.2 --max-tokens 700 \
  --reason "오류 메시지를 이해하기 쉽게 변경" \
  --requirements "PR 본문에 테스트 방법 포함" --safe-mode
```

| 옵션 | 기본값 | 의미 |
| --- | --- | --- |
| `--model` | `gpt-4o-mini` | API 모델명 |
| `--temperature` | `0.2` | 0~2. 낮을수록 표현이 안정적이고 높을수록 다양해질 수 있음 |
| `--max-tokens` | `600` | 생성 토큰 상한. 너무 낮으면 JSON이 잘려 오류가 날 수 있음 |
| `--safe-mode` | 꺼짐 | diff에서 대표적인 키·이메일을 마스킹하고 최대 10개 파일·200줄만 전송 |
| `--reason` | 없음 | 변경 배경을 프롬프트에 명시 |
| `--requirements` | 없음 | 요구사항을 프롬프트에 명시 |

`-model`, `-temperature`, `-max-tokens`, `-safe-mode` 표기도 지원합니다. 모델에 따라 `temperature` 등 지원 파라미터가 다를 수 있으며, 그 경우 API 오류를 그대로 안내합니다.

## 출력 예시

예시는 형식을 설명하기 위한 샘플이며 실제 생성 결과는 diff에 따라 달라집니다.

```text
[INFO] Git status 수집 완료: 1개 파일 변경 감지
[INFO] Git diff 수집 완료: 12줄
[INFO] AI API 요청 중...
[DONE] 커밋 메시지 생성 완료

--- Commit Message ---
fix: 설정 오류 안내 문구 개선

- main.py에서 키 누락 오류에 설정 예시 추가
----------------------
[INFO] AI API 요청 횟수: 1
```

```text
--- PR Title ---
fix: 설정 오류 안내 문구 개선

--- PR Body ---
## Why
- API 키 누락 시 사용자가 해결 방법을 알기 어렵습니다.

## What
- 키 설정 예시를 오류 메시지에 추가했습니다.

## How to Test
- AI_API_KEY를 비운 뒤 python3 B3_2/main.py commit을 실행해 안내를 확인합니다.
----------------------
[INFO] AI API 요청 횟수: 1
```

제목은 줄바꿈을 제거하고 커밋 72자, PR 80자로 제한합니다. PR 본문의 `Why`, `What`, `How to Test`는 프로그램에서 구성하며 각 섹션에 최소 한 개의 불릿을 넣습니다. AI가 항목을 비우면 `확인 후 보완 필요`를 표시하므로 적용 전에 반드시 수정하세요.

## 오류와 안전

- 변경 사항이 없으면 API 호출 없이 안내하고 종료합니다.
- `AI_API_KEY`가 없으면 설정 예시를 출력합니다.
- 인증·네트워크·응답 형식 오류는 원인을 포함한 메시지를 출력합니다.
- 한 명령당 API 요청은 최대 1회이며 횟수를 터미널에 표시합니다.
- `--safe-mode`는 `sk-...` 형태의 키, `API_KEY=` 등 할당문, 이메일을 마스킹합니다. 모든 비밀 형태를 완전히 탐지할 수는 없습니다. 전송 전 `git diff`를 직접 확인하고 민감한 파일을 변경 대상에서 제외하세요.
- 새 파일을 Git에 추가하지 않은 경우 `git status`에는 이름만 나오고 diff 내용은 없습니다. 상세 요약이 필요하면 `git add -N 파일명`을 사용하세요.
- 요청마다 API 사용량에 따른 비용이 발생할 수 있습니다. 특히 여러 번 시도하기 전 diff 범위와 `--max-tokens`를 확인하세요.

## 테스트

```bash
PYTHONPATH=B3_2 python3 -m unittest discover -s B3_2/tests -v
```

테스트는 임시 Git 저장소와 로컬 HTTP 서버를 사용하므로 실제 API 키 없이 실행됩니다.

API 요청 필드와 응답 형식은 [OpenAI Chat Completions API 문서](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create)를 기준으로 했습니다.
