FROM debian:trixie-slim
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends python3 freecad-python3 && apt-get clean
ENV PYTHONPATH=/usr/lib/freecad/lib:/usr/lib/freecad-python3/lib
WORKDIR /work
RUN python3 -c "import FreeCAD, Part, Sketcher; print(FreeCAD.Version())"
