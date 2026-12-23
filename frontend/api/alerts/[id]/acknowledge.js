```javascript
export default async function handler(req, res) {
    if (req.method !== "PATCH") {
        return res.status(405).json({
            error: "Method not allowed"
        });
    }

    const { id } = req.query;

    if (!/^\d+$/.test(String(id))) {
        return res.status(400).json({
            error: "Invalid alert ID"
        });
    }

    const backendUrl = process.env.BACKEND_API_URL;
    const apiKey = process.env.KERNELGUARD_API_KEY;

    if (!backendUrl || !apiKey) {
        return res.status(500).json({
            error: "Backend configuration missing"
        });
    }

    try {
        const response = await fetch(
            `${backendUrl.replace(/\/$/, "")}/api/v1/alerts/${id}/acknowledge`,
            {
                method: "PATCH",
                headers: {
                    "X-API-Key": apiKey
                }
            }
        );

        const data = await response.json();

        return res.status(response.status).json(data);

    } catch (error) {
        console.error("KernelGuard proxy error:", error);

        return res.status(502).json({
            error: "Backend service unavailable"
        });
    }
}
```
