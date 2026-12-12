FROM docker:29-cli AS dockercli
FROM jenkins/jenkins:lts-jdk21

USER root
RUN apt-get update && apt-get install -y --no-install-recommends git python3 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=dockercli /usr/local/bin/docker /usr/local/bin/docker

USER jenkins
RUN jenkins-plugin-cli --plugins workflow-aggregator git
