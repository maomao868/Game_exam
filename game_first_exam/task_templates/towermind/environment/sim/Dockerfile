FROM game-tests:towermind
USER root
RUN mkdir -p /srv /data && chown 65534:65534 /data \
    && cp /repo/game_first_exam/runtime/*.py /repo/game_first_exam/benchmarks/towermind/*.py /srv/ \
    && cp /repo/game_first_exam/benchmarks/towermind/SOURCE.json /srv/
COPY instance.json /srv/instance.json
USER 65534:65534
WORKDIR /srv
