# ENRE Bench 2 评测端部署说明

交付物是待部署的源码，未连接外部服务器。它借鉴策略与回测器分离的方式，不依赖 Backtrader。请勿把数据、结果包或 SSH 私钥放入仓库。私有仓库由独立评测管理员维护，建模账号无写权限、无管理权限、无部署密钥。管理员在可信环境检视、固定提交版本与 protocol.lock 的 SHA-256，安装到独立机器。锁文件只能检查改动，不能替代账号和机器的权限隔离。评测端仅接受队内可信研究代码，不面向互联网公开运行任意程序。

## 服务端

1. 使用单独的 Linux x86-64 主机、非特权 runner 账号和只读独立 Python 3.12 前缀 /opt/py，按 requirements.txt 安装依赖。需要 /usr/bin/bwrap、libseccomp.so.2、可用的用户及 PID 命名空间，不能将比赛文件放进 Python 前缀。每折独立启动，阻止新建网络套接字，仅挂载只读运行库、临时文件系统及基本设备。另用主机限额约束进程数、磁盘和内存。隔离失败即停止。
2. 管理员持有 /opt/enre 下的源码和锁，仅允许 runner 读取。/srv/enre/data/train.csv 为只读官方原件，/srv/enre/log 为 runner 私有记录目录。评测管理员在服务端代码目录执行下列自检。首次部署前用独立测试密钥实测 SSH 权限、拒绝自选命令和转发、核对回执，再投入使用。

       /opt/py/bin/python3 test_bench.py /srv/enre/data/train.csv
       /opt/py/bin/python3 test_lock.py /srv/enre/data/train.csv
       /opt/py/bin/python3 test_gateway.py /srv/enre/data/train.csv

3. 为提交者分配独立 SSH 公钥，受控账号只能通过强制命令执行入口。管理员管理 authorized_keys，在该条公钥前设置如下限制，禁用该账号的其他登录路径、口令及转发，不给建模者普通 shell 或文件传输权限。

       restrict,command="/opt/py/bin/python3 -IB /opt/enre/gateway.py" ssh-ed25519 PUBLIC_KEY

4. 提交机配置 SSH 别名 enre-judge，预先核验主机指纹。运行 sh submit.sh baseline.py。每次仅发送一个最多 64 KiB 的 Python 文件，不接受路径、命令或切分参数。默认每天全队最多 10 次尝试，一次一个任务。只返回内层四种 gap 的汇总及版本标识。协议标识是 protocol.lock 的 SHA-256，必须和独立保管的批准版本比较。以评测端记录为准，本地显示不防伪。网关及主机配置也应由管理员独立审查固定。
5. 选定模型后仅由评测管理员运行 python bench.py outer /srv/enre/data/train.csv /srv/enre/log/JOB_ID/run /srv/enre/log/approved-JOB_ID。outer 读取封存代码并检查内层预测和协议哈希。不得反复按外层结果选参。最后 12 周未开放。若将来启用，必须另审批一版协议。
   
## 模型及本地复核

使用 baseline.py 或 ridge_example.py 的单文件接口 Model(gap)、fit(history)、predict(future)。只能使用主办方数据，禁止把已知答案或全量拟合状态写入代码。future 仅含周、星期、小时和两类负荷及光伏。返回 48 行 [点预测,90%下界,90%上界]。预处理应仅在每折 fit 内拟合，示例见 ridge_example.py。不要向 stdout 打印。模型进程限 4 GiB 地址空间，90 秒 CPU，120 秒墙钟。

本地开发测试可运行 python bench.py inner ../train.csv baseline.py trial01。重现全量开发基准用 python engine.py ../train.csv baseline.py reference_new，输出目录须尚不存在。python controls.py ../train.csv 在当前目录写入对照实验。不要提交输出到 GitHub。

协议固定周三起报，开发区间前 15528 小时，先 40 个内层窗口再 26 个外层窗口，预测 48 小时，训练范围为 [0,t-gap)。全部使用过去可知的历史，测试前 gap 取 0、48、120、168 小时。没有未来侧训练样本，故无测试后 embargo。裁判按起报前 168 小时第 5 和 95 百分位定义极端，点预测同阈值；F1 口径待官方确认。Winkler 为区间宽度加 20 倍越界距离。按周连续 4 周循环分块、3000 次重采样估计配对 MAE 差值范围。
