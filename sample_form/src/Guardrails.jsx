import React, { useState } from "react";
import "./style.css";
function Guardrails() {
    const [aadhaar, setAadhaar] = useState("");
    const [link, setLink] = useState("");
    const [result, setResult] = useState("");

    // Check document link
    function checkLink() {
        if (link.startsWith("https://")) {
            return "Valid Link";
        } else {
            return "Invalid Link";
        }
    }

    // Mask Aadhaar number
    function maskAadhaar() {
        if (!/^\d{12}$/.test(aadhaar)) {
            return "Invalid Aadhaar Number";
        }

        return "XXXX XXXX " + aadhaar.slice(-4);
    }

    // Submit form
    function handleSubmit(e) {
        e.preventDefault();

        let masked = maskAadhaar();
        let linkStatus = checkLink();

        setResult(
            "Aadhaar: " + masked +
            " | Link: " + linkStatus
        );
    }

    return (
        <div>
            <h2>Form Guardrails</h2>

            <form onSubmit={handleSubmit}>
                <label>Aadhaar Number:</label>
                <input
                    type="text"
                    value={aadhaar}
                    onChange={(e) => setAadhaar(e.target.value)}
                    placeholder="Enter 12 digit dummy number"
                />

                <br /><br />

                <label>Document Link:</label>
                <input
                    type="text"
                    value={link}
                    onChange={(e) => setLink(e.target.value)}
                    placeholder="Enter HTTPS link"
                />

                <br /><br />

                <button type="submit">Check</button>
            </form>

            <h3>{result}</h3>
        </div>
    );
}

export default Guardrails;