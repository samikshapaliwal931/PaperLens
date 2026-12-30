import { useState, useRef, useEffect } from "react";
import { ChevronLeft, ChevronRight, BookOpen, Minus, Plus } from "lucide-react";
import {
  getDocument,
  GlobalWorkerOptions,
  type PDFDocumentProxy,
} from "pdfjs-dist";
import worker from "pdfjs-dist/build/pdf.worker.min.mjs?url";

GlobalWorkerOptions.workerSrc = worker;

export function Reader({
  id,
  page,
  go,
}: {
  id: string;
  page: number;
  go: (p: number) => void;
}) {
  const [doc, setDoc] = useState<PDFDocumentProxy>();
  const [zoom, setZoom] = useState(100);
  const [error, setError] = useState("");
  const sheet = useRef<HTMLDivElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    let active = true;
    const task = getDocument({
      url: "/api/library/" + id + "/pdf",
      isEvalSupported: false,
    });
    task.promise
      .then((pdf) => {
        if (active) setDoc(pdf);
      })
      .catch(() => {
        if (active)
          setError(
            "Cannot read this PDF. Try an unlocked PDF with selectable text.",
          );
      });
    return () => {
      active = false;
      void task.destroy();
    };
  }, [id]);
  useEffect(() => {
    if (!doc) return;
    let active = true;
    let cancel = () => {};
    async function draw(pdf: PDFDocumentProxy) {
      const p = await pdf.getPage(page);
      if (!active || !canvas.current) return;
      const el = canvas.current;
      const base = p.getViewport({ scale: 1 });
      const viewport = p.getViewport({
        scale: Math.min(2200 / base.width, 3200 / base.height),
      });
      el.width = Math.floor(viewport.width);
      el.height = Math.floor(viewport.height);
      sheet.current?.scrollTo(0, 0);
      const task = p.render({ canvas: el, viewport });
      cancel = () => task.cancel();
      await task.promise;
    }
    draw(doc).catch(() => {
      if (active) setError("Unable to render this page.");
    });
    return () => {
      active = false;
      cancel();
    };
  }, [page, doc]);
  return (
    <section className="reader">
      <div className="tools">
        <strong>
          <BookOpen />
          Paper
        </strong>
        <button
          aria-label="Previous page"
          disabled={page <= 1}
          onClick={() => go(page - 1)}
        >
          <ChevronLeft />
        </button>
        <span>
          {page} / {doc?.numPages ?? "…"}
        </span>
        <button
          aria-label="Next page"
          disabled={!doc || page >= doc.numPages}
          onClick={() => go(page + 1)}
        >
          <ChevronRight />
        </button>
        <button
          aria-label="Zoom out"
          disabled={zoom <= 75}
          onClick={() => setZoom(zoom - 25)}
        >
          <Minus />
        </button>
        <small>{zoom}%</small>
        <button
          aria-label="Zoom in"
          disabled={zoom >= 225}
          onClick={() => setZoom(zoom + 25)}
        >
          <Plus />
        </button>
      </div>
      <div className="sheet" ref={sheet}>
        {error ? (
          <div className="error">{error}</div>
        ) : doc ? (
          <canvas
            ref={canvas}
            aria-label={"PDF page " + page}
            style={{ width: zoom + "%" }}
          />
        ) : (
          "Loading PDF…"
        )}
      </div>
    </section>
  );
}
