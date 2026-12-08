# B3_2: Git 변경 사항으로 커밋 메시지와 PR 초안 만들기

Python CLI가 현재 Git 프로젝트의 `git status`, `git diff` 결과를 읽고 OpenRouter의 무료 모델에 한 번 요청해 한국어 초안을 출력합니다. **커밋·push·PR 생성은 자동으로 하지 않습니다.** 출력 내용을 사람이 검토해 적용합니다.

## 준비

- Python 3.10 이상, Git, OpenRouter API 키가 필요합니다.
- 외부 Python 패키지는 필요하지 않습니다.
- 명령은 `Isla_Codyssey` Git 저장소 루트에서 실행합니다. CLI는 `B3_2/main.py`에 있습니다.

```bash
git clone https://github.com/Islajin/Isla_Codyssey.git
cd Isla_Codyssey
printf 'API key: '
read -rs OPENROUTER_API_KEY
printf '\n'
export OPENROUTER_API_KEY
python3 B3_2/main.py --help
```

이미 로컬 프로젝트가 있다면 `Isla_Codyssey` 저장소 루트로 이동하세요. 위 명령에서 키를 붙여넣고 Enter를 누르면 숨김 입력으로 받아 현재 터미널의 환경변수에 설정합니다. `OPENROUTER_API_KEY` 값은 환경변수로만 읽습니다. `B3_2/.env` 파일과 `B3_2/` 안의 키 파일은 `B3_2/.gitignore`에서 제외합니다. 실제 키를 README나 명령 기록에 적지 마세요. 기존 OpenAI 키는 OpenRouter 인증에 사용할 수 없습니다.

## 사용법

수정한 파일이 있는 상태에서 실행합니다. `git diff`에 내용이 나오도록 추적 중인 파일을 수정하거나, 새 파일은 `git add -N 파일명`으로 intent-to-add 상태로 만듭니다.

```bash
python3 B3_2/main.py commit --safe-mode
python3 B3_2/main.py pr --safe-mode
```

옵션은 두 명령에 공통으로 적용됩니다.

```bash
python3 B3_2/main.py pr --model nvidia/nemotron-3.5-super-vl:free --temperature 0.2 --max-tokens 700 \
  --reason "오류 메시지를 이해하기 쉽게 변경" \
  --requirements "PR 본문에 테스트 방법 포함" --safe-mode
```

| 옵션 | 기본값 | 의미 |
| --- | --- | --- |
| `--model` | `openrouter/free` | 사용 가능한 무료 모델을 자동 선택. 고정된 `:free` 모델 지정도 가능 |
| `--temperature` | `0.2` | 0~2. 낮을수록 표현이 안정적이고 높을수록 다양해질 수 있음 |
| `--max-tokens` | `600` | 생성 토큰 상한. 너무 낮으면 JSON이 잘려 오류가 날 수 있음 |
| `--safe-mode` | 꺼짐 | diff에서 대표적인 키·이메일을 마스킹하고 최대 10개 파일·200줄만 전송 |
| `--reason` | 없음 | 변경 배경을 프롬프트에 명시 |
| `--requirements` | 없음 | 요구사항을 프롬프트에 명시 |
| `--prompt-version` | `optimized` | `baseline` 또는 `optimized`. 같은 diff로 프롬프트 품질 비교 |

`-model`, `-temperature`, `-max-tokens`, `-safe-mode` 표기도 지원합니다. `openrouter/free`는 실행마다 다른 무료 모델을 선택할 수 있습니다. `--model`로 다른 모델을 지정할 때는 먼저 가격과 지원 파라미터를 확인하세요. 프로그램은 요청에서 추론을 끄고 JSON 객체를 요구합니다. 모델에 따라 지원 파라미터가 다르면 API 오류를 안내합니다.

## 출력 예시

아래 문구는 OpenRouter 무료 모델로 실제 생성한 결과를 간추린 형식 예시입니다. diff와 선택된 모델에 따라 달라집니다.

```text
[INFO] Git status 수집 완료: 2개 파일 변경 감지
[INFO] Git diff 수집 완료: 122줄
[INFO] AI API 요청 중...
[DONE] 커밋 메시지 생성 완료

--- Change Summary ---
OpenAI API에서 OpenRouter API로 변경하고 무료 모델을 연결했습니다.

--- Commit Message ---
OpenRouter API 연동 및 무료 모델 지원 추가

- main.py: API 주소와 키 환경변수를 변경하고 무료 모델 제한 안내 추가
----------------------
[INFO] AI API 요청 횟수: 1
```

```text
--- Change Summary ---
API 연동 주소를 OpenRouter로 변경하고 키 환경변수를 수정했습니다.

--- PR Title ---
OpenRouter 무료 모델로 API 연동 변경

--- PR Body ---
## Why
- OpenRouter 무료 모델로 API 제공자를 전환하기 위해

## What
- API 주소와 기본 모델을 변경했습니다.
- 인증 환경변수를 OPENROUTER_API_KEY로 변경했습니다.

## How to Test
- OPENROUTER_API_KEY를 설정하고 python3 B3_2/main.py pr을 실행합니다.
----------------------
[INFO] AI API 요청 횟수: 1
```

제목은 줄바꿈을 제거하고 커밋 72자, PR 80자로 제한합니다. PR 본문의 `Why`, `What`, `How to Test`는 프로그램에서 구성하며 각 섹션에 최소 한 개의 불릿을 넣습니다. AI가 항목을 비우면 `확인 후 보완 필요`를 표시하므로 적용 전에 반드시 수정하세요.

## iTerm 실행 캡처

2026-12-08 `Isla_Codyssey` 루트에서 `demo_b3_2.py`에 `print("hello B3_2")`를 추가해 실행한 화면입니다. 실제 OpenRouter API로 생성한 결과이며, 키 값은 화면과 저장소에 포함하지 않았습니다. 창 제목에 표시되는 개인 컴퓨터 정보만 캡처 범위에서 제외했습니다. 발표 때는 아래 이미지를 열어 실행 순서대로 보여줄 수 있습니다.

### 1. Git 변경 확인

`git status --short`와 `git diff -- demo_b3_2.py`로 AI에 전달할 변경을 먼저 확인합니다.

![Git status와 diff를 확인한 iTerm 화면](docs/screenshots/git-diff.png)

### 2. 커밋 메시지 생성

`python3 B3_2/main.py commit --safe-mode` 실행 결과입니다. 변경 요약, 제목, 본문, API 요청 1회가 보입니다.

![커밋 메시지를 생성한 iTerm 화면](docs/screenshots/commit.png)

### 3. PR 초안 생성

`python3 B3_2/main.py pr --safe-mode` 실행 결과입니다. PR 제목과 `Why`, `What`, `How to Test`의 불릿을 확인합니다. 예시의 테스트 방법은 AI가 실제 명령을 확인하지 못해 검토가 필요한 상태입니다.

![PR 제목과 본문을 생성한 iTerm 화면](docs/screenshots/pr.png)

<details>
<summary>도움말·오류·옵션·테스트 캡처 모두 보기</summary>

### 4. 실행 환경과 도움말

`python3 --version`과 `python3 B3_2/main.py --help`로 실행 조건과 명령 옵션을 확인했습니다.

![Python 버전과 CLI 도움말을 확인한 iTerm 화면](docs/screenshots/help.png)

### 5. API 키가 없을 때

`OPENROUTER_API_KEY`를 해제한 뒤 실행하니 설정 안내와 API 요청 0회가 출력됐습니다.

![API 키 누락 오류를 확인한 iTerm 화면](docs/screenshots/missing-key.png)

### 6. Git 변경 사항이 없을 때

시연 파일을 잠시 보관해 변경이 없는 상태로 실행한 뒤 원래 상태로 복원했습니다. 안내 문구와 API 요청 0회를 확인했습니다.

![변경 사항이 없을 때의 iTerm 화면](docs/screenshots/no-changes.png)

### 7. 생성 파라미터 변경

같은 한 줄짜리 diff에서 `--temperature 0.8`과 `--max-tokens 350`을 각각 지정해 실행했습니다. 두 옵션 모두 CLI에서 적용됐고 서로 다른 문구가 나왔습니다. 기본 `openrouter/free`가 실행마다 다른 모델을 고를 수 있어, 캡처만으로 특정 파라미터의 효과를 단정할 수는 없습니다.

![temperature 옵션을 변경한 iTerm 화면](docs/screenshots/temperature.png)

![max-tokens 옵션을 변경한 iTerm 화면](docs/screenshots/max-tokens.png)

### 8. 자동 테스트

임시 Git 저장소와 로컬 HTTP 서버를 사용하는 자동 테스트 12개가 통과했습니다.

![자동 테스트 12개가 통과한 iTerm 화면](docs/screenshots/tests.png)

</details>

## 프롬프트 설계와 품질 비교

`build_prompt()`는 Git 상태·diff·선택적인 변경 이유와 요구사항을 함께 보냅니다. `baseline`은 필요한 JSON 필드만 요청합니다. 기본값인 `optimized`는 커밋/PR별 길이와 항목, 관찰된 사실만 적는 요약, 확인되지 않은 테스트 명령을 추측하지 않는 규칙, diff 안의 지시문을 따르지 않는 규칙을 추가합니다.

같은 Git 변경 사항을 유지한 채 아래 두 명령을 실행해 결과를 비교할 수 있습니다. **기본 자동 선택 모델은 실행마다 달라질 수 있으므로** 비교할 때는 두 명령에 같은 고정 무료 모델을 지정합니다. 각 명령은 API를 한 번 호출하므로 비교에는 총 2회 요청이 발생합니다.

```bash
python3 B3_2/main.py pr --safe-mode --model nvidia/nemotron-3.5-super-vl:free \
  --prompt-version baseline --temperature 0.2 --max-tokens 600 \
  --reason "오류 안내 개선" --requirements "테스트 방법 포함"
python3 B3_2/main.py pr --safe-mode --model nvidia/nemotron-3.5-super-vl:free \
  --prompt-version optimized --temperature 0.2 --max-tokens 600 \
  --reason "오류 안내 개선" --requirements "테스트 방법 포함"
```

실제 비교에서 `baseline`은 입력에 없는 테스트 명령을 제안했고, `optimized`는 “실제 테스트 명령 확인 후 실행”이라고 표시했습니다. 이 한 번의 결과가 항상 더 좋은 출력을 보장하지는 않습니다. (1) diff와 일치하는지, (2) 섹션이 구체적인지, (3) 근거 없는 주장·명령이 없는지, (4) 제목 길이와 불릿 형식을 지키는지 사람이 검토합니다.

## 오류와 안전

- 변경 사항이 없으면 API 호출 없이 안내하고 종료합니다.
- `OPENROUTER_API_KEY`가 없으면 설정 안내를 출력합니다.
- 인증·네트워크·응답 형식 오류는 원인을 포함한 메시지를 출력합니다.
- 무료 모델 제공자가 일시적으로 요청을 제한하면 HTTP 429와 안내를 출력합니다. 이때 잠시 후 재시도하거나 다른 `:free` 모델을 선택할 수 있습니다. 무료 계정 자체의 요청 한도도 적용됩니다.
- 한 명령당 API 요청은 최대 1회이며 횟수를 터미널에 표시합니다.
- `--safe-mode`는 `sk-...` 형태의 키, `API_KEY=` 등 할당문, 이메일을 마스킹합니다. 모든 비밀 형태를 완전히 탐지할 수는 없습니다. 전송 전 `git diff`를 직접 확인하고 민감한 파일을 변경 대상에서 제외하세요.
- 새 파일을 Git에 추가하지 않은 경우 `git status`에는 이름만 나오고 diff 내용은 없습니다. 상세 요약이 필요하면 `git add -N 파일명`을 사용하세요.
- 기본 `openrouter/free` 모델은 무료이지만 무료 요청 한도가 있습니다. 다른 모델을 선택하면 과금될 수 있으므로 모델 가격을 먼저 확인하세요.

## 테스트

```bash
PYTHONPATH=B3_2 python3 -m unittest discover -s B3_2/tests -v
```

테스트는 임시 Git 저장소와 로컬 HTTP 서버를 사용하므로 실제 API 키 없이 실행됩니다.

API 요청 필드와 응답 형식은 [OpenRouter Chat Completions 문서](https://openrouter.ai/docs/api/api-reference/chat/create-a-chat-completion)를 기준으로 했습니다. 무료 모델과 한도는 [OpenRouter 무료 모델 안내](https://openrouter.ai/collections/free-models/)에서 확인할 수 있습니다.
