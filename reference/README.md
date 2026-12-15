# 开发参考资料

[来源清单](sources.json)固定六个上游 Skill 的 Git 提交，共 289 个文件。每个工作树在 `reference/skills/<名称>/` 保存自己的完整副本。源码和下载临时目录由 Git 忽略，均不参与套件分发。仅将上游材料用于阅读，使用其内容前请核对原仓库许可。

在仓库根目录运行以下命令。

```sh
# 离线只读核验，报告缺失、修改、额外文件和异常链接
python3 -B reference/fetch.py --check

# 用 Git 从 GitHub 按固定提交下载缺项，完成后再次核验
python3 -B reference/fetch.py

# 从当前已核验的副本离线复制到另一个已有相同清单的工作树
python3 -B reference/fetch.py --copy-to /absolute/worktree

# 在临时目录运行离线测试
python3 -B -m unittest discover -s reference/tests -v
```

下载只取 `commit` 指定的版本，`ref` 记录原分支。`path` 指定资料所在目录，`root_license` 为真时另取仓库根目录的 `LICENSE`。`sha256` 对应入口 `SKILL.md`，`files` 和 `executables` 分别记录全量文件的 SHA-256 和执行权限。脚本不运行上游代码。

两种补齐方式都会先核验目标目录。若已有内容被修改，或 `reference/skills/` 顶层有清单外的文件、目录或链接，脚本会在补入任何缺项前停止，保留原有内容。请先另存改动，将冲突项移出 `reference/skills/` 再重试。

临时副本核验通过后，整包缺失时按目录原子落盘，已有包只逐个补入缺失文件。每次联网请求最多尝试三次。成功返回 0，核验或取回失败返回 1，参数错误返回 2。

## 中断后恢复

通常可以重跑原命令。逐个补入文件时，脚本先创建目标硬链接，再移除临时文件名。若进程在这两步之间被强制终止，`--check` 会报告目标文件有异常链接。

1. 确认没有进程仍在操作该工作树的参考资料。在目标工作树的 `reference/.fetch-*/tree/` 下查找与报错文件对应的临时文件。
2. 确认两条路径均无符号链接，且两个常规文件的设备号和 inode 相同、硬链接数为 2。无法确认时保留两者，继续排查。
3. 仅移除已核实的临时文件名，保留 `reference/skills/` 中的目标文件。回到目标工作树根目录运行 `python3 -B reference/fetch.py --check`。若只剩缺项，再重跑原补齐命令。
