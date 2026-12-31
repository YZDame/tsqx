# 独立出版前的迁移演练

1. 在候选提交运行 bash migration/prepare.sh /tmp/book-backup，目标必须不存在。保管整个目录，尤其是 refs、history.bundle、candidate.bundle、SHA256SUMS 与 GitHub 元数据。运行 git clone -b reader-candidate /tmp/book-backup/candidate.bundle /tmp/restore，按首页复建。原 main 在 archive/original-main，原 examples、docs、templates、scripts、tsqx 和许可证原样可取。da93fed 保留未改动的 book/ 手册。不要把旧 CLI 混入新书的 Python 路径。
2. 切换前冻结写入，重跑备份并比较全部引用。单独核对发布附件、LFS、保护规则、Pages、Actions、webhooks、协作者和外部链接，JSON 清单不能恢复 GitHub 对象编号或密钥。保留源仓库。检查 Compiler、Skill、LaTeX 模板中指向旧 examples、templates/tsqx/ldgeo.asy 与 scripts 的链接。旧 main 的原始文件 URL 在新仓库中需兼容副本或固定到存档提交，不能依赖符号链接。
3. 等维护者确认名称及切换窗口。现有 fork 对上游已分叉，保留 main，另建 upstream-main 指向切换时上游默认分支的精确 SHA，核对后再由维护者选择为默认分支。创建空的非 fork Book，先推 reader-candidate 到空 main，再逐条推 archive/original-main、历史分支与标签，检查重名，禁止镜像推送。用 gh repo view 检查 isFork、parent、defaultBranchRef，并比较 git ls-remote 与本地 SHA。
4. [GitHub 更名规则](https://docs.github.com/en/repositories/creating-and-managing-repositories/renaming-a-repository) 指出复用旧名会取消重定向。若必须保留所有 PR 和 issue URL，保留 fork 名称，为独立书选另一个名称或所有者。若要求同一账号下独立书名 tsqx-book，先确认 tsqx 的既有重定向可回收，再将 fork 改名 tsqx，更新 PR、issue 与 clone 地址并公布对照表，最后才复用 tsqx-book。此方案无法保全所有旧 URL。两方案都需检查旧默认分支的无分支链接。
5. 回退时暂停推送并备份增量，先将新书改回暂存名，再恢复 fork 原名与原默认分支，恢复下游引用并复查 PR、克隆和下载。保留两仓库和全部新增分支。重定向和外部缓存需再次核验。
