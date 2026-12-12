# Báo cáo cá nhân · Day26 Release gate — 2A202603868 · Nguyễn Trọng Truyền

## 1. Thông tin

- Họ tên: Nguyễn Trọng Truyền
- MSSV (trùng `student.yaml`): 2A202603868
- Email: 26ai.truyennt2@vinuni.edu.vn
- Link repository: https://github.com/truien/K5-Track2-DAY26-NguyenTrongTruyen-2A202603868-LLMOps-AgentOps-Release-Observability
- Dataset version: `ds-fe26394594` (bộ thường), `ds-0475d6487a` (bộ peak)
- Hệ điều hành / Python: Linux 7.0 / Python 3.14.4

## 2. CP1 — Trace agent ADK

- Example 1–4 chạy hết, `python src/part1_adk_tracing.py` exit 0. Example 4: `Scored trace_id: ca001ef408d2ba5bb25a4fbe65496487` (score `user-feedback` = 1, NUMERIC).
- Example 1 (span tool `say_hello`) — trace `1e45082477eb9d837a5a4040494ce1d2`:

  ![Example 1](../../submission/evidence/cp1-trace-example1.jpg)
- Example 2 `hello-agent-request` (tag `google-adk`, `cookbook`; metadata `example = named-trace`) — trace `7cc046ffc1e45945b7a38c6772b21439`:

  ![Example 2](../../submission/evidence/cp1-trace-named.jpg)
  ![Example 2 metadata](../../submission/evidence/cp1-trace-named-metadata.jpg)
- Example 3 `research-pipeline` (span riêng `researcher`, `writer`, có token) — trace `da6b87d0b80d7563202002ca26a20baa`:

  ![Example 3](../../submission/evidence/cp1-trace-pipeline.jpg)
- Example 4 `adk-request` (score `user-feedback` = 1) — trace `ca001ef408d2ba5bb25a4fbe65496487`:

  ![Example 4](../../submission/evidence/cp1-trace-score.jpg)
- Vì sao Example 2 dùng `run_async()`: `propagate_attributes` lưu tên/tag/metadata trong OTel context (contextvars) và chỉ gắn vào các span được tạo bên trong khối `with`. `run_async()` chạy ngay trong coroutine/context đang có nên chắc chắn thừa hưởng context đó; `run()` là bản đồng bộ chạy agent ở luồng nền, nên attribute chỉ tới được span nếu context được sao chép sang luồng đó. **Mình đã tự kiểm tra** (`scratch/run_vs_async_experiment.py`, cùng agent `hello_agent`, trace tên `exp-sync-run` và `exp-async-run`, tag `exp-run-vs-async`): trên môi trường của mình (google-adk 2.16.1, langfuse 4.18.0, opentelemetry-api 1.45.2) **`run()` cũng nhận đúng tên, tag và metadata** (trace `0ce2ffba4e38c390a4b889d5e5ce986c`: tag `exp-run-vs-async`, `sync`; metadata `example = sync`; ảnh `submission/evidence/cp1-run-vs-run-async-sync-trace.jpg`), tức là mình không tái hiện được trường hợp mất attribute. Kết luận: dùng `run_async()` vì không phụ thuộc việc thư viện có sao chép context sang luồng nền hay không; với phiên bản ADK/OTel khác `run()` có thể làm mất attribute.

## 3. CP2 — Release unit và baseline

- Digest v1: `sha256:417e8368e80dc27a`.
- Digest chỉ băm `model`, `params`, `prompt`, `tools` (JSON chuẩn hóa, `sort_keys`). `name`, `description`, `commit_message` không vào digest vì chỉ là mô tả, đổi chúng không đổi hành vi nên không được tạo ra "version mới". Đổi temperature 0.2 → 0.9 cho digest `sha256:a20cae0b039ee835`.
- Tổng quan Langfuse (Tracing, 274 trace gốc: 270 `triage`, 3 `invocation [hello_app]`, 1 `adk-request`; trace name `triage:eval-main`, `triage:eval-peak`):

  ![Langfuse tracing overview](../../submission/evidence/langfuse-tracing-overview.png)

- Lọc trace theo version `v1-417e8368` (90 trace):

  ![Filter v1](../../submission/evidence/cp2-langfuse-filter-v1.jpg)
- Metric baseline v1 (n=20, coverage 100%): score 71.7% [category 90.0%, priority 60.0%, escalate 65.0%], json_valid 95.0%, tool_error 0.0%, p95 1082 ms, cost/item $0.000064.
- Field yếu nhất: **priority** (60%) rồi **escalate** (65%). Hai trace minh họa lỗi `priority` (v1, đều được v2 sửa đúng):
  - `T021` — trace `c46a41165816490c8c76ab5c7085117f`: gold `priority=P1`, output `P3` (ticket gấp bị hạ mức ưu tiên).
  - `T027` — trace `f93ddf420b98452c56ce6a92ae818976`: gold `priority=P3`, output `P1` (ticket thường bị nâng quá mức).
  - Ngoài ra v1 còn sai `escalate`: `T006` (`5a17420841eaed41cceb244ccaa6f25d`) và `T010` (`a778f94006851d7ba10d28d0cf3c4417`) đều gold `escalate=false` nhưng output `true`.
- Sửa bundle sau khi đăng ký: lúc mình thử, production đã là v2 nên mình sửa `release/bundles/v2.yaml` (`temperature` 0.1 → 0.2, rồi hoàn tác). `eval --label production` và `release` đều dừng với thông báo "đã bị sửa sau khi đăng ký": digest `sha256:8955dbc29e4b8e22` khác `sha256:7adfd1f45a7d9c57` trong registry, không ghi audit và không đổi registry. Đúng vì version phải bất biến: registry trỏ tới đúng nội dung đã được eval, sửa tại chỗ khiến rollback khôi phục sai thứ đã chạy. Log: `submission/evidence/cp2-edit-registered-bundle.log`.

## 4. CP3 — Eval gate

- INCONCLUSIVE: `gate --baseline scratch/eval-v1-full.json --candidate scratch/eval-v1-limit10.json` → INCONCLUSIVE (exit 2), lý do `candidate: n=10 < min_samples=15`. Log: `submission/evidence/gate-inconclusive.log`.
- Bundle `scratch/v1-temp.yaml` (temperature 0.9): score 55.0% so với 71.7% → **FAIL**. `score_drop` = 0.1667 > 0.02; json_valid 0.95 đạt (bằng ngưỡng), tool_error 0, p95 ratio 1.0, cost ratio 1.0 đều đạt. Log: `submission/evidence/gate-temp-fail.log`.
- INCONCLUSIVE = chưa đủ bằng chứng để kết luận (n nhỏ, judge chưa chấm đủ); FAIL = đủ bằng chứng và hỏng. Không được coi là PASS vì "không thấy lỗi" ≠ "đã chứng minh không lỗi": với n=10 một bundle xấu vẫn có thể trông ổn.
- `score_drop` so với baseline vì bản tụt vài điểm vẫn có thể nằm trên một ngưỡng tuyệt đối (ví dụ 60%) nhưng vẫn là regression so với thứ đang chạy production.

## 5. CP4 — Candidate và phát hành

- v2 (`sha256:7adfd1f45a7d9c57`) nhắm vào priority 60% và escalate 65%: thêm luật priority P1/P2/P3 (mỗi dòng có điều kiện cụ thể), luật escalate (`khi …`), một ví dụ, hạ temperature 0.2 → 0.1. Không đổi model.

| Metric | v1 | v2 |
|---|---|---|
| score | 71.7% | 88.3% |
| category / priority / escalate | 90.0 / 60.0 / 65.0 | 95.0 / 85.0 / 85.0 |
| json_valid | 95.0% | 95.0% |
| p95 latency | 1082 ms | 1152 ms |
| cost / item | $0.000064 | $0.000089 |

- Đánh đổi: cost ×1.39 (giới hạn 2.0), p95 ×1.06 (giới hạn 1.3) vì prompt dài hơn — còn dư biên.
- `paused`: `rel-405ef2a202` (judge-timeout 0.3 → coverage 0.8 < 0.9, INCONCLUSIVE). `promoted`: `rel-4572b3d97b`. Evidence: `submission/reports/rel-4572b3d97b-{baseline,candidate,gate}.json`.
- Link PR thêm `v2.yaml`: https://github.com/truien/K5-Track2-DAY26-NguyenTrongTruyen-2A202603868-LLMOps-AgentOps-Release-Observability/pull/1 — không có ảnh check xanh vì Actions bị khóa do lỗi billing của tài khoản (xem mục 8); gate chạy cục bộ cho PASS.
- So sánh trace v1/v2 cùng ticket `T006`: v1 `5a17420841eaed41cceb244ccaa6f25d` (escalate sai) vs v2 `c2215172a67e4d24b03187ff1c406662` (cả 3 field đúng).

  ![T006 v1](../../submission/evidence/cp4-trace-v1-T006.jpg)
  ![T006 v2](../../submission/evidence/cp4-trace-v2-T006.jpg)

## 6. CP5 — Báo cáo sự cố hotfix

- **Timeline** (UTC, theo `audit_log.jsonl`):
  - 14:57:13 `rel-c5c2deb03d` hotfix v3 → gate FAIL → **blocked**
  - 14:57:20 `rel-2a457b7143` sales ép → **override-promoted** (INC-2601), production = v3
  - sau đó `eval --label production` thấy regression (score 66.7%)
  - 14:57:25 `rel-2d509d5332` **rolled-back** (INC-2602), production = v2
- **Thay đổi hotfix** (`diff` v2 vs v3): chỉ trường `params`: `temperature` 0.1 → 1.3; commit message "Tăng độ sáng tạo cho phần summary gửi khách".
- **Nguyên nhân gốc:** temperature 1.3 → (a) JSON hỏng: trace `8c2fb2737487e0032883fd811240b01b` (T042) và `e7de6f959db1fc174648e145f5e6f2cb` (T049) có `"priority": P3"` thiếu dấu ngoặc; (b) category sai thêm (75% so với 95%). Gate: `json_valid_rate` 0.90 < 0.95 và `score_drop` 0.217 > 0.02; p95 ratio 0.998 và cost ratio 1.0 vẫn đạt.
- **Trace hotfix v3 (JSON hỏng):**

  ![T042](../../submission/evidence/cp5-trace-hotfix-1.jpg)
  ![T049](../../submission/evidence/cp5-trace-hotfix-2.jpg)
- **Nếu chỉ có ngưỡng tuyệt đối:** policy chỉ có hai ngưỡng tuyệt đối là `json_valid_rate` ≥ 0.95 và `tool_error_rate` ≤ 0.05, không có ngưỡng tuyệt đối cho score. Hotfix v3 vẫn bị bắt, nhưng chỉ nhờ `json_valid_rate` = 0.90 (hai ticket T042, T049 hỏng JSON); mức tụt chính là `score` 88.3% → 66.7% (`score_drop` 0.217 so với 0.02) thì ngưỡng tuyệt đối không thấy. Bản thử `scratch/v1-temp.yaml` (temperature 0.9) cho thấy rõ hơn: `json_valid_rate` = 0.95 (đạt), `tool_error_rate` = 0, nên nếu chỉ có ngưỡng tuyệt đối thì **sẽ PASS**, trong khi score tụt 71.7% → 55.0% (`score_drop` 0.167) và gate hiện tại cho FAIL. Vì vậy cần check tương đối so với baseline để bắt hotfix không làm hỏng JSON nhưng làm giảm chất lượng.
- **Override:** reason "Sales yêu cầu lên ngay trong tối nay, chấp nhận rủi ro tạm thời", ticket `INC-2601`. Kiểm soát: chỉ tên override trong `allowed_overrides`, bắt buộc reason + ticket, ghi audit, nên có người thứ hai phê duyệt và tự động hết hạn/đặt nhắc rollback.
- **Rollback:** `rollback --to-version 2 --reason … --ticket INC-2602` — vài giây (audit 14:57:20 → 14:57:25 bao gồm cả bước eval production). Chỉ dời nhãn `production` về version cũ bất biến, không build/deploy lại, không eval lại.
- **Phòng ngừa:** bắt buộc review hai người cho thay đổi `params`/`tools`; không cho override chạy ngoài giờ nếu không có on-call duyệt; cảnh báo drift/score production sau mỗi promote; canary theo session trước khi promote 100%.
- Link PR thêm `v3-hotfix.yaml` (không merge): https://github.com/truien/K5-Track2-DAY26-NguyenTrongTruyen-2A202603868-LLMOps-AgentOps-Release-Observability/pull/2 — không có ảnh check đỏ thật vì Actions bị khóa do lỗi billing (xem mục 8); gate chạy cục bộ cho FAIL.

## 7. Bonus

- B1 — Canary: `tests/test_my_canary.py` kiểm tra (1) session đã gán giữ nguyên cohort khi đổi tỉ lệ 5% → 25% → 0%, (2) sau `abort()` session cũ giữ canary, session mới về stable và danh sách drain được sắp xếp. Hash ổn định theo session_id chưa đủ vì khi tỉ lệ tăng, bucket < tỉ lệ mới có thể lật một session đang mở từ stable sang canary giữa chừng; phải lưu assignment một lần.
- B2 — Drift: PSI = 0.7918 → mức `drift`. Phân phối giao_tre 25% → 57.5%, hang_hong 30% → 5%. Production v2 trên dữ liệu peak: score 81.7% (category 75%, priority 85%, escalate 85%) so với 88.3%, dù bundle không đổi. Đề xuất cảnh báo: PSI > 0.2 kéo dài nhiều cửa sổ liên tiếp + kích thước mẫu tối thiểu, để tránh báo động giả do dao động ngắn hạn; log: `submission/evidence/drift.log`.

## 8. Khó khăn và cách xử lý

- `eval --limit 10` ghi đè report `eval-v1-417e8368.json` (cùng tên file với bản đầy đủ): đã lưu bản limit/full vào `scratch/` và chạy lại bản đầy đủ sau cùng.
- Lần chạy offline đầu (`--no-trace`) bị bỏ, dọn registry/audit rồi chạy lại có trace.
- `eval-v2-7adfd1f4.json` bị ghi đè mỗi lần eval v2 (bộ peak, rồi lần chạy lại `eval --label production` trên bộ thường); số liệu v2 trong báo cáo lấy từ `rel-4572b3d97b-candidate.json`.
- Không gặp lỗi 429/503 từ Gemini: CP1 chạy hết một lần (exit 0, `gemini-3.5-flash`). Chỉ chậm: trace `adk-request` (`ca001ef408d2ba5bb25a4fbe65496487`) mất 2 phút 09 giây, Example 1 (`1e45082477eb9d837a5a4040494ce1d2`) 1 phút 34 giây, nên lệnh bị đưa xuống chạy nền và mình đợi nó kết thúc.
- **GitHub Actions không chạy được (lỗi tài khoản/billing):** lúc 15:46 UTC ngày 2026-12-12, workflow `eval-gate` ở PR #1 (`add-v2` → `ci-base-v1`, run `48993465066`) và PR #2 (`add-v3-hotfix` → `ci-base-v2`, run `48993471519`) đều thất bại sau 2 đến 4 giây với annotation: `The job was not started because your account is locked due to a billing issue.` Repo là public; job không chạy bước nào nên check đỏ ở cả hai PR không phản ánh kết quả gate. Đã thử: bật Actions, đóng và mở lại cả hai PR để kích hoạt workflow, kiểm tra `gh run view --log-failed`. Thay thế: chạy đúng lệnh mà CI dùng trên từng nhánh PR, cho kết quả `python src/run.py ci --candidate release/bundles/v2.yaml` → **PASS** (exit 0, `pytest` 11/11) và `... v3-hotfix.yaml` → **FAIL** (exit 1; `json_valid_rate` 0.90 < 0.95, `score_drop` 0.217 > 0.02).
- **PR vào nhánh phụ:** vì mình đã push toàn bộ kết quả lên `main` (có sẵn v2, v3-hotfix và registry production = v2) nên không còn gì để mở PR "thêm bundle" vào `main`. Mình tạo hai nhánh nền: `ci-base-v1` (registry production = v1, sinh bằng `init`, chưa có v2) và `ci-base-v2` (production = v2, chưa có v3-hotfix), rồi mở PR vào hai nhánh đó. `main` không bị đụng.

## 9. Tự đánh giá

Điểm tự chấm theo `RUBRIC.md` (chưa biết kết quả test ẩn; sẽ cập nhật khi có ảnh PR):

| Tiêu chí | Tự chấm | Lý do |
|---|---:|---|
| C1 — Trace ADK | 9/10 | Đủ 4 trace đúng yêu cầu (Example 1, `hello-agent-request`, `research-pipeline`, `adk-request` có score). Trừ 1 vì phần giải thích `run_async` chưa kiểm chứng bằng trace. |
| C2 — Release unit và baseline | 13/15 | Test digest pass, có `registry.json`, report v1, ảnh lọc `v1-417e8368` và 2 trace. Trừ 2 vì chưa thử sửa `v1.yaml` rồi hoàn tác. |
| C3 — Eval gate | 22/25 | `pytest -q -k gate` pass; có lần INCONCLUSIVE (n=10 < 15) và lần FAIL (`v1-temp`, score_drop 0.167). Không chắc về test ẩn. |
| C4 — Candidate và phát hành | 14/20 | v2 PASS, priority 60% → 85%, escalate 65% → 85%; audit có `paused` rồi `promoted`. Chưa có ảnh PR xanh (mất 3 điểm). |
| C5 — Sự cố hotfix | 14/20 | Hotfix bị BLOCKED, override có reason + ticket, rollback về v2. Chưa có ảnh PR đỏ; câu "chỉ có ngưỡng tuyệt đối" còn yếu. |
| C6 — Báo cáo và nộp bài | 7/10 | Chưa nộp link LMS, chưa chốt MSSV; đã có ảnh trace và các file JSON. |
| **Tổng chính** | **79/100** | Dự kiến khoảng 85 sau khi có ảnh PR xanh và đỏ. |
| B1 / B2 | 4/5 + 4/5 | `canary.py`, `drift.py` đã cài; 2 test canary tự viết; PSI = 0.7918, metric peak 81.7% so với 88.3%. |

- Học được:
  - Release unit là bundle có digest, nên rollback chỉ là dời nhãn `production` về v2 (`sha256:7adfd1f45a7d9c57`), không deploy lại.
  - INCONCLUSIVE khác FAIL: bản `--limit 10` chỉ có n=10 nên gate không đủ bằng chứng để kết luận, dù chưa check nào hỏng.
  - Hotfix v3 (`temperature` 1.3) làm score tụt 88.3% → 66.7% (`score_drop` 0.217 so với giới hạn 0.02); so với baseline mới thấy rõ mức tụt này.
  - Trace mang `version` nên lọc đúng bundle trên Langfuse (v1: 90 trace, v3: 20 trace).

## 10. Tài liệu tham khảo

- Slide Day26, Langfuse Cookbook "Observability for Google ADK".
