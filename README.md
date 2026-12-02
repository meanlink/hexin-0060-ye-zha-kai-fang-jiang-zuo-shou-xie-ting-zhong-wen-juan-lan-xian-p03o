# 页栅 · 开放讲座手写听众问卷栏线修齐

青园公益讲座记录组要把纸质反馈问卷归入模版。过去裁图时歪斜的底线和跨栏手写笔划都算短断线，批量重描容易覆盖原答复，修稿也常用错版。本服务记录栏线位置、扫描横纵片的统计量和每栏的独立保护见证；演示只使用合成统计，不收集姓名或问卷内容。

```sh
cp .env.example .env
docker compose up -d --build --wait
curl -fsS http://127.0.0.1:18489/health
docker compose exec -T backend python -m scripts.seed_demo
```

网关 18489，直连 API 19489，数据库 17989。合约在 `/openapi.json`。三种演示账号为 admin、operator、viewer，密码为账号加 `-hexin-demo`。操作员录扫描栏并送检，管理员独立验栏和签收，旁观者读台账。向 `POST /auth/login` 提交 JSON 取得 JWT。

1. 09:15 查 `/form-editions/F-14`，编号 1 至 3 的边界在 340、650、1000 px。
2. 以 `POST /scan-sheets` 开 `SCAN-77`。向 `/slices` 录入每栏的边缘数、断线率、上下偏移。
3. 扫完全部 3 栏后请求 `/diagnose`。只扫描一栏无法送检。
4. 模型报告第一栏整齐，第二栏模板偏斜，第三栏笔划穿栏。第二栏安排恢复到 650 px。
5. 主管用 `/witness` 逐栏确认。第三栏只确认保留笔划，系统拒绝重画。
6. 09:45 逐栏见证完整后执行 `/release`。读回保护标记交给记录组。

## 样片更正与重判

训练样片的标签可以更正，已送检但未签收的扫描件会按新一版样片重判。

- 用 `GET /training-samples` 读当前样片与版本号，以 `POST /training-samples/corrections` 提交更正；一次提交多栏时算一个新版本。
- 更正确认后，状态为 `queued`、`review` 的扫描件进入 `rechecking`，由 worker 按新样片重判。重判期间原判和原见证照常可读，`GET /scan-sheets/{code}` 的 `reverify_columns` 列出待主管重验的栏。
- 新判仍允许重描、且目标坐标没变时，原见证继续有效；可重描性与目标坐标任一变化，该栏标记 `reverify_required`，原见证转为失效并保留在 `earlier_witnesses`，需主管重新 `/witness`。
- 重判未完成前 `/release` 被拒绝。更正与签收同时提交时按到达先后定：先签收的扫描件保持原判与原见证，不再重判；先被更正的扫描件要等新判才能签收。
- 已签收（`accepted`）的扫描件留原判和原见证，后续更正不再改动。
- 连续更正以最新标签为准；先前的重判任务若晚到，按 `superseded` 作废，不会用旧样片覆盖。
- 重判失败时扫描件进入 `recheck_failed`，可 `POST /scan-sheets/{code}/rejudge/retry` 重试。

标准化边缘数、断线率、上下偏差的绝对差与平均偏移后，使用线性 SVM 判定原始状态。独立选取同版栏坐标，遮住笔划的修订不能签发。共 24 份合成标注样片。Nginx、FastAPI、Python worker、PostgreSQL、Redis 提供五服务。配置见 `.env.example`，角色及状态见 SQL 和路由。也可单启数据库及 Redis，在 backend 内运行 `uvicorn main:app` 和 `python -m core.queue_worker`。MIT License。
