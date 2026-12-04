# 청라 아크원 푸르지오 오피스텔 필름 — 편집 가능한 프로젝트

영상은 **타임라인 JSON 한 장**으로 다시 만들 수 있습니다. 장면 순서, 카메라 움직임, 자막, 나레이션 위치, 효과음을 모두 JSON에서 고칩니다.
원본 이미지·영상·VR(저작권 자료)은 이 저장소에 넣지 않았습니다. 로컬 폴더 `$ARKONE_ASSETS`(기본 `/home/user/arkone-assets`)에 둡니다.

| 파일 | 내용 |
| --- | --- |
| `project/opening15.json` | 15초 오프닝 테스트 |
| `project/master120.json` · `master120.srt` | 120초 마스터(얼굴 없는 판, AI 나레이션) |
| `project/hook30.json` · `hook30_subs.json` · `vo_hook30.json` | **30초 훅판**(얼굴 없음). 0~3초 "청라에 최고 49층" → "이 집, 아파트 아닙니다" → 평면 → 발코니 → 서해 방향 → 댓글 "아크원" DM. `tools/hook30_gen.py` 로 master_v2 장면을 재사용해 만듭니다 |
| `project/peak30.json` · `peak30.srt` · `vo_peak30.json` | **30초 '청라의 정점'판**(얼굴 없음, 약 31초). 훅 "청라의 정점 / 완성된 라이프" → 공식 프리미엄 6가지(교통·브랜드타운·조망·통학길·생활·멀티 발코니 OT) 한 화면씩 → 6가지 한눈에 → 댓글 "아크원" DM. `tools/peak30_gen.py` 가 나레이션 길이로 컷 시간을 정함. 음악 `"style":"pulse"`(아르페지오·스테레오·하이셸프), 자막 `cap_in .2`. 분양가상한제(아파트 전용) 문구 없음 |
| `tools/film30_gen.py` → `$OUT/film30_ad.json` · `film30_dm.json` | **30초 필름형 2종**(대표 확정 12-05, B안 풀블리드). '청라의 정점' 구성에 명조 헤드라인·금색 명조 숫자·영문 라벨, 블루아워 톤(`sat`·`crush`), 글자가 타워 뒤로 지나가는 깊이 컷(`fg_mask` + 자막 `behind`), 엔드카드 4초. **ad**=유료광고 방문 예약(아래 문의하기 버튼), **dm**=댓글 '아크원' DM. 연락처는 비공개 `homebiz-ops/studio/arkone/contact.json` 에서 읽고 결과 JSON은 저장소 밖에만 씀. 명조체: Noto Serif KR(OFL)을 `$ARKONE_ASSETS/fonts/` 에 둠 |
| `tools/promo/promo_render.cjs <ad\|dm>` (+`promo.html`, `project/vo_promo.json`) | **모션그래픽 안내판 ~41초**(분양광고형). 조감도 인트로 → 단지 개요 카운터 → 교통 개략 노선도(선이 그려지고 점이 달림) → 생활 지도+아이콘 → 교육 체크리스트 → 조망·멀티 발코니 → CTA. 여자 안내 나레이션(SunHi +6%)·자막·pulse 음악. HTML 장면을 Playwright로 프레임마다 찍어 ffmpeg로 묶음. `--still 2,10` 은 미리보기 정지화면. 먼저 `python3 tools/vo.py project/vo_promo.json $ARKONE_ASSETS/out/vo_promo`. 연락처는 비공개 contact.json, 결과는 `$ARKONE_ASSETS/out/promo/` |
| `project/master_v2.json` · `master_subs.json` | **120초 마스터 v2**(얼굴 없는 판). 아바타판 v2와 같은 디자인·시네마틱 효과 |
| `project/avatar_full.json` · `avatar_full_subs.json` | **송도평당 아바타판 v2**. 전체 화면 시네마틱 영상 + 왼쪽 아래에 배경을 지운 수정이(화면 바닥에 붙여 가슴선까지) |
| `project/avatar124.json` · `avatar_subs.json` | 아바타판 v1(위 영상 1080x1020, 아래 수정이). v2로 대체 |
| `project/vo.json` | 나레이션 문장(지시서 그대로) |
| `assets-manifest.json` | 쓴 자료의 URL·해상도·출처 페이지·취득일·사용권 상태, 뺀 자료와 이유 |
| `view-check.md` | 방위·조망 검증표 |
| `tools/` | 렌더러와 보조 도구 |

## 다시 만들기
1. 자료를 준비합니다. 공식 홈페이지 원본은 `$ARKONE_ASSETS/raw` 에 둡니다(`assets-manifest.json` 의 URL).
2. VR 파노라마를 만듭니다: `python3 tools/pano.py equi raw/vr/media/<scene>/ work/eq/s007.jpg`
3. 평면 3D를 만듭니다.
   - `python3 tools/plan_prep.py raw/img/pages/unit_ot/unit_plan_105ob.jpg work/plan/105ob`
   - `node tools/plan3d_render.js work/plan/105ob work/plan3d_frames/105ob 7.6 30 0` (three.js 0.160)
4. 나레이션을 만듭니다: `python3 tools/vo.py project/vo.json out/vo`
5. 영상을 렌더합니다: `python3 tools/render.py project/master120.json out.mp4`
   - 미리보기 스틸: `--still 3,30,90 <폴더> --scale 0.4`
6. 음악·효과음·나레이션을 섞습니다: `python3 tools/audio.py project/master120.json out/vo mix.wav` → ffmpeg 로 합칩니다.
7. 아바타판 v2는 배경을 지워 얹습니다: `python3 tools/avatar_key.py film.mp4 avatar.mp4 mix.wav out.mp4 [x y scale]`
   - 아바타 영상의 검은 배경을 가장자리에서부터 지웁니다. 검은 옷은 남습니다.
   - 기본 위치는 왼쪽 아래(x 0, y 1161, 크기 0.55)이고, 화면 바닥에 붙입니다. 원본에서 0,120~1080,1500 구간(가슴선까지)을 잘라 씁니다.
   - 화면 끝에 닿은 변은 그대로 자르고, 화면 안쪽 변만 부드럽게 흐립니다.
   - 자막은 수정이 머리 위(y 1010), 고지 문구는 그 위(y 962)에 둡니다.
   - v1(위아래 분할)은 `tools/compose_avatar.sh` 입니다.

## v2 디자인(아바타판·마스터 공통)
- **시네마틱**: 영화식 위아래 검은 띠(오프닝·엔딩), 드론처럼 흔들리는 카메라, 하늘·건물을 나눈 시차 이동, 빛줄기, 금빛 라이트릭 전환, 필름 색보정(할레이션·그레인)
- **글자**: 섹션 번호 키커(예: 01 OCEAN VIEW)와 금색 선, 큰 제목, 보조 문구를 왼쪽에 정렬합니다. 핵심 낱말은 남색 띠 자막에 금색으로 표시합니다.
- **어둡게 깔기**(`scrims`): `edge: top/bottom` 으로 화면 위·아래 끝에서 서서히 어두워지게 합니다. 화면 가운데에 띠로 깔면 줄처럼 보입니다.
- **평면도 원색**: 평면도 장면은 `"grade": false` 로 필름 색보정을 빼서 원본처럼 흰 바탕으로 둡니다(색보정을 넣으면 누렇게 보임).
- **고지**: 화면 아래 작은 글씨로 넣었습니다. 예상 조망, CG 연출, 예정 시설, 치수 미검증을 알립니다.

## 한계(지시서 4·7항)
- **유료 영상 생성 API는 쓰지 않았습니다.** 결제 승인이 없었고 Blender도 없습니다.
  - 대신 공식 이미지·영상에 2.5D 카메라(밀기·당기기·하강), 구름 통과 레이어, 렌즈 플레어, 색보정을 넣었습니다.
  - 평면은 Three.js 3D로 만들었습니다.
- **보이지 않는 외관은 만들지 않았습니다.** 장면 사이는 다른 공식 앵글로 넘어갑니다.
- **노을·야경은 공식 주간 조감도의 색을 바꾼 CG 연출**입니다. 화면에 그렇게 적었습니다.
- **3D 평면은 공식 기본형 도면의 검은 벽체를 세운 것**입니다. 치수는 검증하지 않았고 가구는 도면 그림으로 둡니다.
- **음악은 직접 합성**했습니다(오케스트라 녹음 아님). 라이선스 오케스트라 음원으로 바꾸려면 `audio.py` 출력 대신 음원을 넣으면 됩니다.
