// S60 — 홈·홈 편집의 페이지 래퍼는 PageContainer(width="wide")를 쓰되, 열 수별 최대 폭은
// 기존 규약(설계 §5.1 v1.6 · utils/homeLayout.ts containerMaxWidthClass — 1열 672 · 2열 896 ·
// 3열 1152)을 그대로 유지한다. PageContainer의 max-w-5xl과 같은 속성이 겹치므로 important(!)로
// 덮어쓴다(Tailwind 클래스 순서에 기대지 않음). JIT가 찾을 수 있게 클래스 문자열은 리터럴로 둔다.
export function homeContainerWidthClass(cols: number): string {
  if (cols >= 3) return '!max-w-6xl'
  if (cols === 2) return '!max-w-4xl'
  return '!max-w-2xl'
}
