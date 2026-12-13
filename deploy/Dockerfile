FROM eclipse-temurin:8-jre-jammy
WORKDIR /app
ENV TZ=Asia/Shanghai
COPY newbee-mall-1.0.0-SNAPSHOT.jar app.jar
COPY upload/ /opt/upload/
EXPOSE 28089
ENV JAVA_OPTS="-Xms256m -Xmx256m"
ENTRYPOINT ["sh","-c","java $JAVA_OPTS -jar /app/app.jar --spring.profiles.active=k8s"]
