import React, { useState } from "react";
import { Document, Page, pdfjs } from "react-pdf";
import "react-pdf/dist/esm/Page/AnnotationLayer.css";
import "react-pdf/dist/esm/Page/TextLayer.css";

pdfjs.GlobalWorkerOptions.workerSrc = `//cdnjs.cloudflare.com/ajax/libs/pdf.js/${pdfjs.version}/pdf.worker.js`;

export default function App() {
  const [file, setFile] = useState(null);
  const [pdfUrl, setPdfUrl] = useState("");
  const [images, setImages] = useState([]);
  const [pageNumber, setPageNumber] = useState(1);
  const [numPages, setNumPages] = useState(null);

  const uploadPDF = async () => {
    const formData = new FormData();
    formData.append("file", file);

    const res = await fetch("http://localhost:8000/upload-pdf", {
      method: "POST",
      body: formData
    });
    const data = await res.json();
    setPdfUrl(`http://localhost:8000/download-pdf/${data.job_id}`);
    setImages(data.images);
  };

  return (
    <div style={{ display: "flex", height: "100vh" }}>
      <div style={{ flex: 1, overflow: "auto", padding: "10px" }}>
        <input
          type="file"
          accept="application/pdf"
          onChange={(e) => setFile(e.target.files[0])}
        />
        <button onClick={uploadPDF}>Upload</button>
        {pdfUrl && (
          <Document
            file={pdfUrl}
            onLoadSuccess={({ numPages }) => setNumPages(numPages)}
          >
            <Page pageNumber={pageNumber} width={400} />
          </Document>
        )}
        {pdfUrl && (
          <div>
            <button onClick={() => setPageNumber(pageNumber - 1)} disabled={pageNumber <= 1}>
              Prev
            </button>
            <span> Page {pageNumber} of {numPages} </span>
            <button onClick={() => setPageNumber(pageNumber + 1)} disabled={pageNumber >= numPages}>
              Next
            </button>
          </div>
        )}
      </div>

      <div style={{ flex: 1, overflow: "auto", padding: "10px", background: "#f9f9f9" }}>
        {images.length > 0 && (
          <img
            src={`http://localhost:8000${images[pageNumber - 1]}`}
            alt={`Page ${pageNumber} visual`}
            style={{ maxWidth: "100%" }}
          />
        )}
      </div>
    </div>
  );
}
