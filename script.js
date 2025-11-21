document.getElementById("analyzeBtn").addEventListener("click", async () => {
    const name = document.getElementById("name").value;
    const age = document.getElementById("age").value;
    const symptoms = document.getElementById("symptoms").value;

    if (!symptoms) {
        alert("Please enter patient symptoms!");
        return;
    }

    try {
        const res = await fetch("/triage", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ name, age, symptoms })
        });

        const data = await res.json();

        document.getElementById("resName").textContent = data.name;
        document.getElementById("resAge").textContent = data.age;

        const diffList = document.getElementById("differentialsList");
        diffList.innerHTML = "";
        data.analysis.differentials.forEach(d => {
            const li = document.createElement("li");
            li.textContent = d;
            diffList.appendChild(li);
        });

        const stepsList = document.getElementById("stepsList");
        stepsList.innerHTML = "";
        data.analysis.steps.forEach(s => {
            const li = document.createElement("li");
            li.textContent = s;
            stepsList.appendChild(li);
        });

        document.getElementById("resultBox").style.display = "block";
    } catch (err) {
        console.error(err);
        alert("Error analyzing symptoms. Check server logs.");
    }
});
