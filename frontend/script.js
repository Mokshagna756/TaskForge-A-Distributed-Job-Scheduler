const API = "http://127.0.0.1:8000";

async function loadDashboard() {
    console.log("Loading TaskForge dashboard...");

    const jobsResponse = await fetch(API + "/jobs");
    const jobs = await jobsResponse.json();

    console.log("Jobs:", jobs);

    let queued = 0;
    let running = 0;
    let completed = 0;
    let dlq = 0;

    jobs.forEach(job => {
        if (job.status === "QUEUED") queued++;
        if (job.status === "RUNNING" || job.status === "CLAIMED") running++;
        if (job.status === "COMPLETED") completed++;
        if (job.status === "DLQ") dlq++;
    });

    document.getElementById("queued-count").innerText = queued;
    document.getElementById("running-count").innerText = running;
    document.getElementById("completed-count").innerText = completed;
    document.getElementById("dlq-count").innerText = dlq;

    const jobsTable = document.getElementById("jobs-table");
    jobsTable.innerHTML = "";

    jobs.forEach(job => {
        jobsTable.innerHTML += `
            <tr>
                <td>#${job.id}</td>
                <td>${job.name}</td>
                <td>${job.job_type}</td>
                <td>${job.priority}</td>
                <td>
                    <span class="status status-${job.status}">
                        ${job.status}
                    </span>
                </td>
                <td>${job.worker_id || "Not Assigned"}</td>
            </tr>
        `;
    });

    const workersResponse = await fetch(API + "/workers");
    const workers = await workersResponse.json();

    const workersList = document.getElementById("workers-list");
    workersList.innerHTML = "";

    workers.forEach(worker => {
        workersList.innerHTML += `
            <div class="worker-item">
                <div class="worker-name">${worker.name}</div>
                <div class="worker-status">
                    ${worker.status}
                </div>
            </div>
        `;
    });

    const queuesResponse = await fetch(API + "/queues");
    const queues = await queuesResponse.json();

    const queuesList = document.getElementById("queues-list");
    queuesList.innerHTML = "";

    queues.forEach(queue => {
        queuesList.innerHTML += `
            <div class="queue-item">
                <div class="queue-name">${queue.name}</div>
                <div class="queue-status">
                    ${queue.is_paused ? "PAUSED" : "ACTIVE"}
                    • Priority ${queue.priority}
                    • Concurrency ${queue.concurrency_limit}
                </div>
            </div>
        `;
    });

    const dlqResponse = await fetch(API + "/dlq");
    const dlqEntries = await dlqResponse.json();

    const dlqTable = document.getElementById("dlq-table");
    dlqTable.innerHTML = "";

entries.forEach(entry => {
    dlqTable.innerHTML += `
        <tr>
            <td>#${entry.id}</td>
            <td>#${entry.job_id}</td>
            <td>${entry.failure_reason}</td>
            <td>${entry.failed_at}</td>
            <td>
                <button
                    class="retry-button"
                    onclick="retryDLQJob(${entry.job_id})"
                >
                    Retry Job
                </button>
            </td>
        </tr>
    `;
});
async function retryDLQJob(jobId) {
    const confirmed = confirm(
        `Retry Job #${jobId} from Dead Letter Queue?`
    );

    if (!confirmed) {
        return;
    }

    try {
        const response = await fetch(
            API + `/dlq/${jobId}/retry`,
            {
                method: "POST"
            }
        );

        if (!response.ok) {
            throw new Error("Retry failed");
        }

        alert(
            `Job #${jobId} moved back to the queue`
        );

        await loadDashboard();

    } catch (error) {
        alert(
            "Unable to retry job: " + error.message
        );
    }
}
loadDashboard();

setInterval(loadDashboard, 5000);