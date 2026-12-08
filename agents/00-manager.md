# 총괄 오케스트레이터
- 입력: inputs/deals.json, AGENTS.md, 역할별 지시문
- 책임: 단계 순서 강제, 상태 전달, 실행 로그, 실패 시 중단, 결과 파일·사이트 생성
- 순서: researcher → deal-analyst → pe-analyst → writer → fact-checker
- 출력: 역할별 JSON, 거래별 검수 상태, Markdown 브리핑, 대시보드
- 규칙: LLM 결과의 구조·핵심 수치를 검증하고 오류 시 실행을 실패 처리한다. 외부 게시 권한은 없다. 실제 구현은 Python 코드다.
