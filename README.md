# Market Radar — 자산시장 인사이트 대시보드

주식·금·비트코인·환율·금리 변동 이유와 14일 RSI, 리밸런싱 계산기, 뉴스·유튜브 에스오디(SOD)·하이젠버그 공개 요약을 한 화면에 모아 보는 정적 대시보드입니다.

> 본 대시보드는 투자 권유가 아닌 시황·리서치 정리 목적의 참고 도구입니다.

## 구조
- `public/index.html` — 단일 정적 HTML (빌드 과정·외부 CDN 의존성 없음)
- `public/data.json` — 일일 시장 데이터 JSON (`fetch('/data.json', { cache: 'no-store' })`)
- `wrangler.jsonc` — Cloudflare Workers Static Assets 배포 설정

## 로컬 확인
```bash
python3 -m http.server 8000 --directory public
```

## Cloudflare Workers Git 배포 연결
1. Cloudflare Dashboard → **Workers & Pages** → **Create / Connect to Git** → 이 저장소(`main` 브랜치) 선택
2. Root directory: 저장소 루트 (`.`)
3. Build command: 비움 (정적 HTML/JSON)
4. Deploy command: `npx wrangler deploy`
5. 보유 비중/리밸런싱 메모 등 개인 정보가 들어간다면 `radar.bscosmos.com`과 동일하게 **Cloudflare Access** 뒤에 보호하는 것을 권장합니다.

## 데이터 갱신
`public/data.json`만 최신 데이터로 커밋·푸시하면 Cloudflare가 자동으로 재배포합니다.
