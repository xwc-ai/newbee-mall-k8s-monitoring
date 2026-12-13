# newbee-mall-k8s-monitoring

《云计算与大数据》课程大作业：基于 Prometheus 与 Grafana 的电商商城服务监控告警系统——以 newbee-mall 为例。

本仓库承载**全部 Kubernetes 部署配置、监控/告警/仪表盘配置与压测脚本**；商城应用源码（含数据库初始化脚本 newbee_mall_schema.sql 与商品图片包 upload.zip）位于配套公开仓库 <https://github.com/xwc-ai/newbee-mall>。两仓库配合可按本文档在单节点 Kubernetes 集群上完整复现“部署—监控—告警—压测—弹性伸缩”闭环。

## 一、仓库结构

```
.
├── deploy/
│   ├── Dockerfile              # 商城镜像构建文件（eclipse-temurin:8-jre-jammy）
│   ├── 01-mysql.yaml           # MySQL Deployment + Service（initdb ConfigMap 挂载）
│   ├── 02-redis.yaml           # Redis Deployment + Service
│   ├── 03-mall.yaml            # 商城 Deployment(2副本) + NodePort Service + headless Service
│   ├── 04-monitoring.yaml      # Prometheus 配置/Deployment/Service + Alertmanager 配置/Deployment/Service
│   ├── 05-grafana.yaml         # Grafana provisioning + Deployment + Service
│   ├── 06-grafana-dashboard.yaml  # 商城监控仪表盘 ConfigMap（5 面板）
│   ├── 07-hpa.yaml             # HPA（CPU 50%，min 2 / max 4）
│   └── 08-metrics-server.yaml  # metrics-server v0.6.4
└── tools/
    └── node_load.py            # 节点内容错压测脚本（150 线程 / 420s，逐请求容错）
```

配套源码仓库 <https://github.com/xwc-ai/newbee-mall> 中本组修改点：

- `pom.xml`：新增 spring-boot-starter-actuator 与 micrometer-registry-prometheus，暴露 /actuator/prometheus；
- `src/main/java/ltd/newbee/mall/common/Constants.java`：FILE_UPLOAD_DIC 改为容器内 Linux 路径 /opt/upload/；
- `src/main/resources/application-k8s.properties`：新增 k8s profile，MySQL/Redis 指向集群 Service，暴露监控端点。

## 二、环境依赖

- 云服务器：阿里云 ECS 2 vCPU / 4 GiB（Alibaba Cloud Linux 3），单节点 Kubernetes v1.28.2（kubeadm + containerd + Flannel，按课程实操课件搭建）
- 节点已安装 Docker（用于构建镜像）与 kubectl
- 本地构建机：JDK 17（以 `--release 8` 编译）、Maven 3.9
- 安全组放行：30089（商城）、30090（Prometheus）、30030（Grafana）、30093（Alertmanager）

## 三、复现步骤

1. 克隆源码仓库并构建 jar：

   ```bash
   git clone https://github.com/xwc-ai/newbee-mall.git
   cd newbee-mall
   mvn clean package -DskipTests -Dmaven.compiler.release=8
   ```

2. 将 jar、源码仓库中的 `src/main/resources/upload.zip`、本仓库 `deploy/` 上传到服务器 `/root/mall/`，解压图片：

   ```bash
   unzip upload.zip -d upload
   ```

3. 构建并导入镜像（containerd 命名空间 k8s.io）：

   ```bash
   docker build -t newbee-mall:1.0 -f deploy/Dockerfile .
   docker save newbee-mall:1.0 | ctr -n k8s.io images import -
   ```

4. 初始化数据库 ConfigMap 并按序部署：

   ```bash
   kubectl create configmap mysql-initdb --from-file=newbee_mall_schema.sql
   kubectl apply -f deploy/01-mysql.yaml -f deploy/02-redis.yaml -f deploy/03-mall.yaml
   kubectl apply -f deploy/08-metrics-server.yaml -f deploy/04-monitoring.yaml -f deploy/05-grafana.yaml -f deploy/06-grafana-dashboard.yaml -f deploy/07-hpa.yaml
   ```

5. 验证：

   ```bash
   kubectl get pods,svc,hpa
   curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:30089/
   ```

## 四、访问方式（节点公网 IP 替换为实际值）

| 入口 | 地址 | 说明 |
|---|---|---|
| 商城前台 | http://<节点IP>:30089/ | 测试账号 13700002703 / 123456 |
| 商城后台 | http://<节点IP>:30089/admin | admin / 123456 |
| Prometheus | http://<节点IP>:30090 | 抓取 /actuator/prometheus |
| Grafana | http://<节点IP>:30030 | admin / admin123，首页即商城监控仪表盘 |
| Alertmanager | http://<节点IP>:30093 | 演示用空接收器，生产接钉钉/邮件 |

## 五、压测、告警与弹性伸缩验证

```bash
kubectl get hpa -w                      # 另开终端观察副本数
python3 tools/node_load.py              # 节点内压测：150 线程 / 420s
```

- 告警规则 MallHighCPU：`process_cpu_usage{job="newbee-mall"} > 0.3` 持续 1m 进入 Firing，并由 Prometheus 推送 Alertmanager；
- HPA：CPU 利用率相对 request(100m) 超过 50% 触发扩容，min 2 / max 4；
- 演示顺序：先 `kubectl patch hpa newbee-mall --type=json -p '[{"op":"replace","path":"/spec/maxReplicas","value":2}]' 固定副本观察告警 Firing，再放开 max=4 观察自动扩容后告警恢复、压测结束后缩容回 2。

## 六、第三方组件与来源声明

- 商城基础代码 newbee-mall：作者十三（<https://github.com/newbee-ltd/newbee-mall>），GPL-3.0 许可（见源码仓库 LICENSE）；本组在其上修改上传路径、新增监控依赖与 k8s profile，并保留原有库存扣减等修复。
- 基础镜像 eclipse-temurin:8-jre-jammy、mysql:8.0、redis:7-alpine、prom/prometheus:v2.48.0、grafana/grafana:10.2.2、prom/alertmanager:v0.26.0、metrics-server:v0.6.4 均来自公开镜像仓库。
- 本组在 AI 编程助手辅助下完成配置编写与问题排查，人工完成全部部署操作、压测与结果核验。

## 七、已知限制与排查记录

- 单节点集群，MySQL 使用 hostPath 存储，仅用于课程演示，不具备生产高可用能力。
- 受 2C4G 内存限制，HPA 上限设为 4 副本、商城 JVM 堆 256m；压测并发 300 时曾触 512Mi 内存 limit 导致 OOMKilled，已将 limits 提升至 768Mi 并改用逐请求容错的压测脚本。
- Alertmanager 演示环境未接真实通知通道。
