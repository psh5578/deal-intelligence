# Codex 실행 지시문 (선택)

프로젝트 폴더를 Codex에서 열고 아래를 입력하세요.

> AGENTS.md와 agents/의 역할별 지시문, inputs/deals.json을 읽어라. 총괄 역할로 researcher → deal-analyst → pe-analyst → writer → fact-checker를 순차 수행하라. 가능하면 각 전문 역할을 별도 서브에이전트로 실행하고 각 결과 JSON을 다음 역할에 전달하라. 서브에이전트 기능이 없으면 역할별 별도 호출이 아니었다는 점을 기록하라. 각 역할의 실제 실행 결과를 runs/codex/에 보관하고, 원문 대조 및 사람의 최종 승인 원칙을 유지하라. 기존 runs/demo는 변경하지 마라. 실행 모드·모델·사용한 도구·실패를 실제대로 기록하고, 실행하지 않은 작업을 성공으로 기록하지 마라. python -m unittest discover -s scripts -p 'test_*.py'를 실행한 뒤 결과를 요약하라. 비공개 정보나 API 키는 입력·커밋하지 마라.

이 절차는 Codex 환경에 따라 다르게 작동할 수 있으며 제출 전 실제 생성된 파일을 검토해야 한다. API 사용 없이 정적 사이트의 기본 시연은 이미 가능하다.
