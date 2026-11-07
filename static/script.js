// ========================================================
// AI RESUME GENERATOR
// ========================================================

let generatedResume = null;

const sampleResumeData = {
    name: "Riya Sharma",
    email: "riya.sharma@gmail.com",
    phone: "+91 98765 43210",
    linkedin: "https://www.linkedin.com/in/riya-sharma",
    github: "https://github.com/riyasharma",
    portfolio: "https://riya-portfolio.dev",
    education: "B.Tech in Computer Science, XYZ University, 2023-2027 | CGPA: 8.8",
    skills: "Python, Java, SQL, HTML, CSS, JavaScript, Machine Learning, Pandas, NumPy, Git",
    projects: "AI Resume Generator – Built a Flask-based app that generates ATS-friendly resumes and cover letters using AI, Jan 2025 – Mar 2025\nStudent Performance Dashboard – Developed an interactive dashboard to analyze learning outcomes using Python and Power BI, Sep 2024 – Dec 2024",
    experience: "Software Intern, ABC Tech, Jun 2024 – Aug 2024 – Worked on backend APIs, optimized database queries, and improved application performance by 25%.\nWeb Development Intern, CodeCraft Studio, Jan 2024 – May 2024 – Built responsive frontend components and collaborated with designers to ship features.",
    certifications: "Google Data Analytics Certificate – Coursera, 2024\nAWS Cloud Practitioner – Amazon, 2023",
    extracurricular: "President, University Coding Club – Organized technical workshops and hackathons\nCampus Mentor, Student Support Program – Guided peers in Python and web development",
    languages: "English (Fluent), Hindi (Native)",
    summary: "Motivated software developer with experience building web applications, data-driven dashboards, and AI-powered tools. Strong in Python, SQL, JavaScript, and problem-solving with a focus on creating practical solutions and improving user experience.",
    company: "Microsoft",
    job_role: "software",
    template: "classic",
    job_description: `Software Developer

Responsibilities:
- Design and develop software applications.
- Write clean and maintainable code.
- Debug and troubleshoot software applications.
- Develop REST APIs.
- Work with databases.
- Collaborate with development teams.
- Perform software testing.
- Participate in code reviews.

Requirements:
- Strong programming skills in Python, Java or JavaScript.
- Knowledge of Data Structures and Algorithms.
- Understanding of Object-Oriented Programming.
- Knowledge of HTML, CSS and JavaScript.
- Basic SQL knowledge.
- Database fundamentals.
- Git and GitHub.
- Strong problem-solving skills.`
};

let authMode = "login";

function showAuthPanel(mode) {
    authMode = mode;
    const panel = document.getElementById("authPanel");
    const nameField = document.getElementById("authName");
    const tabs = document.querySelectorAll(".tab-btn");

    if (panel) panel.classList.remove("hidden");
    if (nameField) {
        nameField.classList.toggle("hidden", mode !== "register");
        nameField.required = mode === "register";
    }

    tabs.forEach(tab => {
        tab.classList.toggle("active", tab.dataset.mode === mode);
    });
}

async function submitAuthForm(event) {
    event.preventDefault();
    const name = document.getElementById("authName")?.value.trim() || "";
    const email = document.getElementById("authEmail")?.value.trim() || "";
    const password = document.getElementById("authPassword")?.value || "";

    if (!email || !password) {
        showError("Email and password are required.");
        return;
    }

    const endpoint = authMode === "register" ? "/auth/register" : "/auth/login";
    const payload = authMode === "register" ? { name, email, password } : { email, password };

    try {
        const response = await fetch(endpoint, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || "Authentication failed.");

        showToast(authMode === "register" ? "Account created." : "Logged in successfully.");
        document.getElementById("authPanel")?.classList.add("hidden");
        await refreshAuthState();
    } catch (error) {
        showError(error.message);
    }
}

async function logoutUser() {
    try {
        const response = await fetch("/auth/logout", { method: "POST" });
        if (!response.ok) throw new Error("Could not log out.");
        await refreshAuthState();
        showToast("Logged out successfully.");
    } catch (error) {
        showError(error.message);
    }
}

async function refreshAuthState() {
    const status = document.getElementById("authStatus");
    const logoutBtn = document.getElementById("logoutBtn");
    const guestButtons = document.querySelectorAll(".guest-auth-button");

    try {
        const response = await fetch("/auth/me");
        if (!response.ok) {
            if (status) status.classList.add("hidden");
            guestButtons.forEach((button) => button.classList.remove("hidden"));
            if (logoutBtn) logoutBtn.classList.add("hidden");
            return;
        }
        const result = await response.json();

        const isLoggedIn = Boolean(result.user);
        if (status) status.classList.add("hidden");
        guestButtons.forEach((button) => {
            button.classList.toggle("hidden", isLoggedIn);
        });
        if (logoutBtn) logoutBtn.classList.toggle("hidden", !isLoggedIn);
    } catch (error) {
        console.warn("Auth state unavailable.", error);
    }
}

function fillSampleData() {
    const fieldMap = {
        name: "name",
        email: "email",
        phone: "phone",
        linkedin: "linkedin",
        github: "github",
        portfolio: "portfolio",
        education: "education",
        skills: "skills",
        projects: "projects",
        experience: "experience",
        certifications: "certifications",
        extracurricular: "extracurricular",
        languages: "languages",
        summary: "summary",
        company: "company",
        template: "template",
        job_description: "job_description"
    };

    Object.entries(fieldMap).forEach(([field, id]) => {
        const element = document.getElementById(id);
        if (element) {
            element.value = sampleResumeData[field] || "";
        }
    });

    const roleSelect = document.getElementById("job_role");
    if (roleSelect) {
        roleSelect.value = sampleResumeData.job_role || "";
    }

    loadJobDescription();
    updateLivePreview();
    showToast("Sample data loaded.");
}


// ========================================================
// JOB DESCRIPTIONS
// ========================================================

const jobDescriptions = {

    aiml: `AI/ML Intern

Responsibilities:
- Develop and implement machine learning models using Python.
- Clean, preprocess and analyze datasets.
- Apply machine learning algorithms to real-world problems.
- Work with supervised and unsupervised learning techniques.
- Evaluate and improve model performance.
- Collaborate with the development team on AI-based projects.
- Prepare technical documentation and reports.

Requirements:
- Knowledge of Python programming.
- Understanding of Machine Learning concepts.
- Experience with NumPy, Pandas and Scikit-learn.
- Knowledge of data preprocessing and data visualization.
- Understanding of classification and regression.
- Good analytical and problem-solving skills.
- Strong communication and teamwork skills.

Preferred:
- Natural Language Processing.
- TensorFlow or PyTorch.
- Git and GitHub.`,

    software: `Software Developer

Responsibilities:
- Design and develop software applications.
- Write clean and maintainable code.
- Debug and troubleshoot software applications.
- Develop REST APIs.
- Work with databases.
- Collaborate with development teams.
- Perform software testing.
- Participate in code reviews.

Requirements:
- Strong programming skills in Python, Java or JavaScript.
- Knowledge of Data Structures and Algorithms.
- Understanding of Object-Oriented Programming.
- Knowledge of HTML, CSS and JavaScript.
- Basic SQL knowledge.
- Database fundamentals.
- Git and GitHub.
- Strong problem-solving skills.`,

    data: `Data Analyst

Responsibilities:
- Collect and clean datasets.
- Analyze data to identify trends and patterns.
- Create reports and visualizations.
- Perform statistical analysis.
- Build dashboards.
- Present data-driven insights.

Requirements:
- Strong Python knowledge.
- Pandas and NumPy.
- SQL.
- Statistics.
- Data analysis and visualization.
- Matplotlib, Power BI or Tableau.
- Strong analytical skills.`,

    frontend: `Frontend Developer

Responsibilities:
- Build responsive and accessible web interfaces.
- Develop reusable components with JavaScript and modern frameworks.
- Collaborate with designers and backend engineers.
- Optimize web performance and cross-browser compatibility.
- Test and debug user-facing features.

Requirements:
- HTML, CSS and JavaScript.
- React or a similar frontend framework.
- Responsive design and accessibility fundamentals.
- Git, REST APIs and browser developer tools.`,

    backend: `Backend Developer

Responsibilities:
- Design reliable server-side applications and REST APIs.
- Work with databases, authentication and data validation.
- Write maintainable code and automated tests.
- Debug performance and production issues.

Requirements:
- Python, Java, Node.js or a similar backend language.
- SQL and database fundamentals.
- REST APIs, Git and software testing.
- Object-oriented programming and problem solving.`,

    fullstack: `Full Stack Developer

Responsibilities:
- Build complete web features across frontend and backend.
- Integrate APIs, databases and responsive interfaces.
- Review code, test functionality and troubleshoot defects.
- Collaborate with product and design teams.

Requirements:
- HTML, CSS, JavaScript and a frontend framework.
- Python, Node.js or Java with REST APIs.
- SQL, Git and deployment fundamentals.`,

    uiux: `UI/UX Designer

Responsibilities:
- Create user flows, wireframes and polished interface designs.
- Conduct user research and usability testing.
- Build prototypes and maintain design systems.
- Collaborate with product and engineering teams.

Requirements:
- Figma or similar design tools.
- Interaction design, visual design and prototyping.
- User research, accessibility and communication skills.`,

    devops: `DevOps / Cloud Engineer

Responsibilities:
- Automate build, test and deployment workflows.
- Monitor systems and improve reliability.
- Manage cloud infrastructure and containerized applications.
- Maintain secure development and release processes.

Requirements:
- Linux, Git and scripting.
- Docker, CI/CD and cloud fundamentals.
- Networking, monitoring and infrastructure as code.`,

    cybersecurity: `Cybersecurity Analyst

Responsibilities:
- Monitor security events and investigate incidents.
- Identify vulnerabilities and recommend mitigations.
- Support security audits, documentation and response plans.
- Analyze logs and communicate security findings.

Requirements:
- Networking, Linux and security fundamentals.
- Threat analysis, vulnerability assessment and SIEM concepts.
- Attention to detail, documentation and problem solving.`,

    product: `Product Manager

Responsibilities:
- Define product goals, requirements and delivery priorities.
- Research customer needs and analyze product metrics.
- Write user stories and coordinate cross-functional teams.
- Communicate roadmap decisions and measure outcomes.

Requirements:
- Product discovery, prioritization and agile methods.
- User research, analytics and clear communication.
- Stakeholder management and problem solving.`

};


// ========================================================
// LOAD JOB DESCRIPTION
// ========================================================

function loadJobDescription() {
    const role = document.getElementById("job_role").value;
    const description = document.getElementById("job_description");

    if (jobDescriptions[role]) {
        description.value = jobDescriptions[role].trim();
    } else {
        description.value = "";
    }

    updateLivePreview();
}


// ========================================================
// FORM DATA HELPERS
// ========================================================

function getFieldValue(id) {
    const field = document.getElementById(id);
    return field ? field.value.trim() : "";
}

function collectFormData() {
    const jobRoleSelect = document.getElementById("job_role");
    const targetRole = jobRoleSelect && jobRoleSelect.value ? jobRoleSelect.selectedOptions[0].textContent.trim() : "";

    return {
        name: getFieldValue("name"),
        target_role: targetRole,
        email: getFieldValue("email"),
        phone: getFieldValue("phone"),
        linkedin: getFieldValue("linkedin"),
        github: getFieldValue("github"),
        portfolio: getFieldValue("portfolio"),
        company: getFieldValue("company"),
        education: getFieldValue("education"),
        skills: getFieldValue("skills"),
        projects: getFieldValue("projects"),
        experience: getFieldValue("experience"),
        certifications: getFieldValue("certifications"),
        extracurricular: getFieldValue("extracurricular"),
        languages: getFieldValue("languages"),
        summary: getFieldValue("summary"),
        job_description: getFieldValue("job_description"),
        template: document.getElementById("template") ? document.getElementById("template").value : "classic"
    };
}

const SAVED_RESUMES_KEY = "resume_generator_saved_resumes";

function getSavedResumes() {
    try {
        const raw = localStorage.getItem(SAVED_RESUMES_KEY);
        return raw ? JSON.parse(raw) : [];
    } catch (error) {
        console.warn("Saved resumes unavailable.", error);
        return [];
    }
}

function setSavedResumes(resumes) {
    try {
        localStorage.setItem(SAVED_RESUMES_KEY, JSON.stringify(resumes));
    } catch (error) {
        console.warn("Could not persist saved resumes.", error);
    }
}

function renderSavedResumes() {
    const panel = document.getElementById("savedResumesList");
    if (!panel) return;

    const saved = getSavedResumes();
    if (!Array.isArray(saved) || saved.length === 0) {
        panel.innerHTML = "<p>No saved resumes yet.</p>";
        renderCompareOptions([]);
        return;
    }

    panel.innerHTML = saved.map(item => `
        <div class="saved-item">
            <div>
                <strong>${escapeHTML(item.name || "Saved Resume")}</strong>
                <small>${escapeHTML(item.role || "General")}</small>
            </div>
            <div class="saved-actions">
                <button type="button" data-load-id="${item.id}" onclick="loadSavedResume(this.dataset.loadId)">Load</button>
                <button type="button" class="danger-btn" data-delete-id="${item.id}" onclick="deleteSavedResume(this.dataset.deleteId)">Delete</button>
            </div>
        </div>
    `).join("");
    renderCompareOptions(saved);
}

function renderCompareOptions(saved) {
    ["compareResumeA", "compareResumeB"].forEach((selectId, index) => {
        const select = document.getElementById(selectId);
        if (!select) return;
        const previousValue = select.value;
        select.innerHTML = saved.map(item =>
            `<option value="${escapeHTML(item.id)}">${escapeHTML(item.name || "Saved Resume")}</option>`
        ).join("");
        if (saved.some(item => String(item.id) === previousValue)) {
            select.value = previousValue;
        } else if (index === 1 && saved.length > 1) {
            select.value = String(saved[1].id);
        }
        select.disabled = saved.length < 2;
    });
}

function populateFormFromProfile(profile) {
    if (!profile || typeof profile !== "object") return;

    const map = {
        name: "name",
        email: "email",
        phone: "phone",
        linkedin: "linkedin",
        github: "github",
        education: "education",
        summary: "summary",
        job_description: "job_description",
        project: "projects",
        projects: "projects",
        experience: "experience",
        certifications: "certifications",
        extracurricular: "extracurricular",
        languages: "languages",
        skills: "skills",
    };

    Object.entries(map).forEach(([sourceKey, targetId]) => {
        const value = profile[sourceKey];
        if (value === undefined || value === null) return;
        const element = document.getElementById(targetId);
        if (!element) return;

        if (Array.isArray(value)) {
            element.value = value.join("\n");
        } else if (typeof value === "object") {
            element.value = JSON.stringify(value, null, 2);
        } else {
            element.value = String(value);
        }
    });

    const templateSelect = document.getElementById("template");
    if (templateSelect && profile.template) {
        templateSelect.value = profile.template;
    }

    if (profile.target_role) {
        const roleSelect = document.getElementById("job_role");
        if (roleSelect) {
            const option = Array.from(roleSelect.options).find(option => option.textContent.toLowerCase().includes(String(profile.target_role).toLowerCase()));
            if (option) roleSelect.value = option.value;
        }
    }

    updateLivePreview();
}

function continueWithImportedProfile(profile) {
    if (document.getElementById("name")) {
        populateFormFromProfile(profile);
        showToast("Resume imported. Please review the extracted fields.");
        return;
    }

    try {
        sessionStorage.setItem("resume_generator_pending_import", JSON.stringify(profile));
        window.location.assign("/");
    } catch (error) {
        showError("Could not prepare the imported profile. Please try again.");
    }
}

async function importProfileData() {
    const source = document.getElementById("importSource");
    const fileInput = document.getElementById("resumeImportFile");

    if (fileInput && fileInput.files && fileInput.files[0]) {
        const file = fileInput.files[0];
        const extension = file.name.split(".").pop().toLowerCase();
        if (extension === "json") {
            try {
                const profile = JSON.parse(await file.text());
                continueWithImportedProfile(profile);
            } catch (error) {
                showError("Could not read that JSON resume. Check that the file contains valid JSON.");
            }
            return;
        }

        const formData = new FormData();
        formData.append("resume", file);
        try {
            const response = await fetch("/import-resume", { method: "POST", body: formData });
            const result = await response.json();
            if (!response.ok) throw new Error(result.error || "Could not import this resume.");
            continueWithImportedProfile(result.profile);
        } catch (error) {
            showError(error.message);
        }
        return;
    }

    if (!source || !source.value.trim()) {
        showError("Paste some profile data or choose a resume file to import.");
        return;
    }

    const text = source.value.trim();
    try {
        const parsed = JSON.parse(text);
        continueWithImportedProfile(parsed);
    } catch (error) {
        try {
            const response = await fetch("/import-resume", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ text })
            });
            const result = await response.json();
            if (!response.ok) throw new Error(result.error || "Could not import this resume.");
            continueWithImportedProfile(result.profile);
        } catch (importError) {
            showError(importError.message);
        }
    }
}

function base64UrlEncode(value) {
    return btoa(unescape(encodeURIComponent(value)))
        .replace(/\+/g, "-")
        .replace(/\//g, "_")
        .replace(/=+$/g, "");
}

function base64UrlDecode(value) {
    const normalized = value.replace(/-/g, "+").replace(/_/g, "/");
    const padded = normalized + "=".repeat((4 - normalized.length % 4) % 4);
    return decodeURIComponent(escape(atob(padded)));
}

function shareResumeLink() {
    const saved = getSavedResumes();
    const payload = document.getElementById("name")
        ? collectFormData()
        : saved[0]?.data;
    if (!payload) {
        showError("Save a resume in the builder before creating a share link.");
        return;
    }
    const encoded = base64UrlEncode(JSON.stringify(payload));
    const shareUrl = new URL("/", window.location.origin);
    shareUrl.searchParams.set("resume", encoded);
    const input = document.getElementById("shareLinkInput");
    if (input) input.value = shareUrl.toString();

    navigator.clipboard.writeText(shareUrl.toString()).then(() => {
        showToast("Share link generated and copied.");
    }).catch(() => {
        showToast("Share link generated. Copy it from the field.");
    });
}

function applyPendingImportedProfile() {
    if (!document.getElementById("name")) return;
    const rawProfile = sessionStorage.getItem("resume_generator_pending_import");
    if (!rawProfile) return;

    try {
        const profile = JSON.parse(rawProfile);
        sessionStorage.removeItem("resume_generator_pending_import");
        populateFormFromProfile(profile);
        showToast("Resume imported. Please review the extracted fields.");
    } catch (error) {
        sessionStorage.removeItem("resume_generator_pending_import");
        showError("Could not load the imported resume. Please import it again.");
    }
}

function applySharedResume() {
    const params = new URLSearchParams(window.location.search);
    const encoded = params.get("resume");
    if (!encoded || !document.getElementById("name")) return;

    try {
        const profile = JSON.parse(base64UrlDecode(encoded));
        populateFormFromProfile(profile);
        setTimeout(() => {
            generateResume();
        }, 200);
    } catch (error) {
        console.warn("Shared resume could not be loaded.", error);
    }
}

function compareSavedResume() {
    const saved = getSavedResumes();
    if (!Array.isArray(saved) || saved.length === 0) {
        showError("Save a resume first to compare it.");
        return;
    }

    const firstId = document.getElementById("compareResumeA")?.value;
    const secondId = document.getElementById("compareResumeB")?.value;
    if (!firstId || !secondId || firstId === secondId) {
        showError("Choose two different saved resumes to compare.");
        return;
    }
    const first = saved.find(item => String(item.id) === firstId);
    const second = saved.find(item => String(item.id) === secondId);
    if (!first || !second) {
        showError("One of the selected resumes could not be found.");
        return;
    }

    const firstData = first.generated || first.data || {};
    const secondData = second.generated || second.data || {};
    const firstSkills = Array.isArray(firstData.skills) ? firstData.skills : String(firstData.skills || "").split(/[,\n]/).map(item => item.trim()).filter(Boolean);
    const secondSkills = Array.isArray(secondData.skills) ? secondData.skills : String(secondData.skills || "").split(/[,\n]/).map(item => item.trim()).filter(Boolean);
    const firstScore = Number(firstData.ats_score) || 0;
    const secondScore = Number(secondData.ats_score) || 0;

    const compareBox = document.getElementById("compareResults");
    if (!compareBox) return;

    compareBox.classList.remove("hidden");
    compareBox.innerHTML = `
        <h4>Resume comparison</h4>
        <p><strong>ATS score difference:</strong> ${Math.abs(firstScore - secondScore)} points</p>
        <div class="compare-row">
            <div class="compare-card">
                <h5>${escapeHTML(first.name || "First resume")}</h5>
                <p><strong>ATS score:</strong> ${firstScore || "Not generated"}</p>
                <p><strong>Summary:</strong> ${escapeHTML(firstData.summary || "No summary yet.")}</p>
                <p><strong>Skills:</strong> ${escapeHTML(firstSkills.join(", ") || "None")}</p>
            </div>
            <div class="compare-card">
                <h5>${escapeHTML(second.name || "Second resume")}</h5>
                <p><strong>ATS score:</strong> ${secondScore || "Not generated"}</p>
                <p><strong>Summary:</strong> ${escapeHTML(secondData.summary || "No summary yet.")}</p>
                <p><strong>Skills:</strong> ${escapeHTML(secondSkills.join(", ") || "None")}</p>
            </div>
        </div>
    `;
}

function saveCurrentResume() {
    const data = collectFormData();
    if (!data.name) {
        showError("Please enter your name before saving the resume.");
        return;
    }

    const saved = getSavedResumes();
    const record = {
        id: Date.now().toString(),
        name: data.name,
        role: data.target_role || data.job_description || "General",
        template: data.template || "classic",
        data: data,
        generated: generatedResume,
        savedAt: new Date().toISOString()
    };

    const next = [record, ...saved.filter(item => item.name !== data.name || item.role !== (data.target_role || data.job_description || "General"))].slice(0, 8);
    setSavedResumes(next);
    renderSavedResumes();
    showToast("Resume saved locally.");
}

function loadSavedResume(id) {
    const saved = getSavedResumes();
    const item = saved.find(entry => entry.id === id);
    if (!item) return;

    const data = item.data || {};
    if (!document.getElementById("name")) {
        try {
            sessionStorage.setItem("resume_generator_pending_import", JSON.stringify(data));
            if (item.generated) {
                sessionStorage.setItem("resume_generator_pending_generated", JSON.stringify(item.generated));
            }
            window.location.assign("/");
        } catch (error) {
            showError("Could not open this saved resume in the builder.");
        }
        return;
    }
    const fieldMap = {
        name: data.name || "",
        email: data.email || "",
        phone: data.phone || "",
        linkedin: data.linkedin || "",
        github: data.github || "",
        education: data.education || "",
        skills: data.skills || "",
        projects: data.projects || "",
        experience: data.experience || "",
        extracurricular: data.extracurricular || "",
        languages: data.languages || "",
        summary: data.summary || "",
        job_description: data.job_description || "",
        template: data.template || "classic"
    };

    Object.entries(fieldMap).forEach(([key, value]) => {
        const element = document.getElementById(key);
        if (element) element.value = value || "";
    });

    const roleSelect = document.getElementById("job_role");
    if (roleSelect && data.target_role) {
        const candidate = Array.from(roleSelect.options).find(option => option.textContent.toLowerCase().includes(String(data.target_role).toLowerCase()));
        if (candidate) roleSelect.value = candidate.value;
    }

    const templateSelect = document.getElementById("template");
    if (templateSelect && fieldMap.template) templateSelect.value = fieldMap.template;

    updateLivePreview();
    showToast("Saved resume loaded.");
}

function deleteSavedResume(id) {
    const next = getSavedResumes().filter(item => item.id !== id);
    setSavedResumes(next);
    renderSavedResumes();
    showToast("Saved resume removed.");
}

function suggestJobRoles() {
    const skills = document.getElementById("skills").value.trim();
    if (!skills) {
        showError("Please add at least one skill before suggesting roles.");
        return;
    }

    const panel = document.getElementById("roleSuggestions");
    if (!panel) return;

    panel.classList.remove("hidden");
    panel.innerHTML = "<p>Finding the best-fit roles...</p>";

    fetch("/suggest-roles", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ skills })
    })
        .then(async response => {
            const data = await response.json();
            if (!response.ok) throw new Error(data.error || "Could not suggest roles.");
            panel.innerHTML = "";
            (data.roles || []).forEach(item => {
                const card = document.createElement("div");
                card.className = "role-card";
                card.innerHTML = `<strong>${escapeHTML(item.role)}</strong><p>${escapeHTML(item.reason)}</p>`;
                panel.appendChild(card);
            });
        })
        .catch(error => {
            panel.innerHTML = `<p>${escapeHTML(error.message)}</p>`;
        });
}

function copyText(elementId, successMessage) {
    const element = document.getElementById(elementId);
    if (!element) return;

    const text = element.innerText.trim();
    if (!text) return;

    navigator.clipboard.writeText(text).then(() => {
        showToast(successMessage || "Copied!");
    }).catch(() => {
        showToast("Copy failed. Please try again.");
    });
}

function copyCoverLetter() {
    const content = document.getElementById("coverLetterText");
    if (!content) return;
    navigator.clipboard.writeText(content.innerText).then(() => {
        showToast("Cover letter copied!");
    }).catch(() => {
        showToast("Copy failed. Please try again.");
    });
}

function closeModal() {
    const modal = document.getElementById("coverLetterModal");
    if (modal) modal.classList.add("hidden");
}

async function saveDraft() {
    const data = collectFormData();
    if (!data.name) {
        showError("Please enter your name before saving a draft.");
        return;
    }

    try {
        const response = await fetch("/drafts", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(data)
        });
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || "Could not save draft.");

        showToast(`Draft saved: ${result.name}`);
    } catch (error) {
        showError(error.message);
    }
}

async function loadDrafts() {
    try {
        const response = await fetch("/drafts");
        const drafts = await response.json();
        const panel = document.getElementById("draftsList");
        if (!panel) return;

        panel.classList.remove("hidden");
        if (!Array.isArray(drafts) || drafts.length === 0) {
            panel.innerHTML = "<p>No saved drafts yet.</p>";
            return;
        }

        panel.innerHTML = drafts.map(draft => `
            <div class="draft-item">
                <strong>${escapeHTML(draft.name || "Untitled draft")}</strong>
                <span>${escapeHTML(draft.target_role || "General")}</span>
                <button type="button" data-draft-id="${draft.id}" onclick="applyDraft(this.dataset.draftId)">Load</button>
            </div>
        `).join("");
    } catch (error) {
        showError("Could not load drafts.");
    }
}

async function applyDraft(id) {
    try {
        const response = await fetch(`/drafts`);
        const drafts = await response.json();
        const draft = (drafts || []).find(item => item.id === id);
        if (!draft) return;

        const fieldMap = {
            name: draft.name || "",
            email: draft.email || "",
            target_role: draft.target_role || "",
            summary: draft.summary || "",
            skills: Array.isArray(draft.skills) ? draft.skills.join(", ") : "",
            projects: draft.projects || "",
            experience: draft.experience || "",
            certifications: draft.certifications || "",
            job_description: draft.job_description || "",
            template: draft.template || "classic"
        };

        Object.entries(fieldMap).forEach(([key, value]) => {
            const element = document.getElementById(key === "target_role" ? "job_role" : key === "skills" ? "skills" : key === "summary" ? "summary" : key === "job_description" ? "job_description" : key);
            if (element) {
                if (key === "target_role") {
                    const matchingOption = Array.from(element.options).find(option => option.textContent.toLowerCase().includes(value.toLowerCase()));
                    if (matchingOption) element.value = matchingOption.value;
                } else {
                    element.value = value;
                }
            }
        });

        const templateSelect = document.getElementById("template");
        if (templateSelect && draft.template) templateSelect.value = draft.template;

        updateLivePreview();
        showToast("Draft loaded successfully.");
    } catch (error) {
        showError("Draft could not be loaded.");
    }
}

async function generateCoverLetter() {
    const data = collectFormData();
    if (!data.name) {
        showError("Please enter your name before generating a cover letter.");
        return;
    }

    try {
        const response = await fetch("/cover-letter", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(data)
        });
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || "Could not generate cover letter.");

        const modal = document.getElementById("coverLetterModal");
        const text = document.getElementById("coverLetterText");
        if (modal && text) {
            text.innerText = result.cover_letter || "";
            modal.classList.remove("hidden");
        }
    } catch (error) {
        console.error(error);
        showError(error.message);
    }
}

function showToast(message) {
    const container = document.getElementById("toastContainer");
    if (!container) return;

    const toast = document.createElement("div");
    toast.className = "toast";
    toast.innerText = message;
    container.appendChild(toast);

    setTimeout(() => {
        toast.classList.add("fade-out");
        setTimeout(() => toast.remove(), 400);
    }, 1800);
}

function renderGeneratedResume(result) {
    if (!result) {
        document.getElementById("result").classList.add("hidden");
        return;
    }

    // ATS Score Card
    document.getElementById("score").innerText = result.ats_score || 0;

    // ATS Breakdown
    const breakdownDiv = document.getElementById("atsBreakdown");
    breakdownDiv.innerHTML = "";
    (result.ats_breakdown || []).forEach(item => {
        const row = document.createElement("div");
        row.className = "breakdown-row";
        const maxScore = Number(item.max_score) || 100;
        const score = Number(item.score) || 0;
        const percent = Math.min(100, Math.max(0, (score / maxScore) * 100));
        row.innerHTML = `
            <div class="breakdown-label">
                <span>${escapeHTML(item.category)}</span>
                <strong>${score}/${maxScore}</strong>
            </div>
            <div class="progress-track">
                <span style="width: ${percent}%"></span>
            </div>
            <p>${escapeHTML(item.feedback || "")}</p>
        `;
        breakdownDiv.appendChild(row);
    });

    const suggestionNode = document.getElementById("atsSuggestion");
    if (suggestionNode) {
        suggestionNode.innerText = result.suggestion || "Keep your resume tailored to the target job description.";
    }

    // Summary
    const summaryElement = document.getElementById("summaryResult") || document.getElementById("summary");
    if (summaryElement) {
        summaryElement.innerText = result.summary || "";
    }

    // Skills Tags
    const skillsDiv = document.getElementById("skillsResult");
    skillsDiv.innerHTML = "";
    if (result.skills && result.skills.length > 0) {
        result.skills.forEach(skill => {
            const span = document.createElement("span");
            span.className = "skill";
            span.innerText = skill;
            skillsDiv.appendChild(span);
        });
    } else {
        skillsDiv.innerHTML = "<p>No skills suggested yet.</p>";
    }

    // Projects
    const projectsDiv = document.getElementById("projectsResult");
    projectsDiv.innerHTML = "";
    if (result.projects && result.projects.length > 0) {
        result.projects.forEach(project => {
            const div = document.createElement("div");
            div.className = "project";
            div.innerHTML = `
                <strong>${escapeHTML(project.title)}</strong>
                <p>${escapeHTML(project.description)}</p>
            `;
            projectsDiv.appendChild(div);
        });
    }

    // Certifications
    const certificationsSection = document.getElementById("certificationsSection");
    const certificationsDiv = document.getElementById("certificationsResult");
    if (certificationsSection && certificationsDiv) {
        certificationsDiv.innerHTML = "";
        if (result.certifications && result.certifications.length > 0) {
            certificationsSection.classList.remove("hidden");
            result.certifications.forEach(certification => {
                const div = document.createElement("div");
                div.className = "certification-item";
                div.innerText = certification;
                certificationsDiv.appendChild(div);
            });
        } else {
            certificationsSection.classList.add("hidden");
            certificationsDiv.innerHTML = "<p>No certifications provided.</p>";
        }
    }

    // Missing Keywords
    const keywordsDiv = document.getElementById("keywords");
    keywordsDiv.innerHTML = "";
    if (result.missing_keywords && result.missing_keywords.length > 0) {
        result.missing_keywords.forEach(keyword => {
            const span = document.createElement("span");
            span.className = "keyword";
            span.innerText = keyword;
            keywordsDiv.appendChild(span);
        });
    } else {
        keywordsDiv.innerHTML = "<p>No major missing keywords found.</p>";
    }

    document.getElementById("result").classList.remove("hidden");
    updateLivePreview();
}

async function generateResume() {
    const data = collectFormData();

    if (!data.name) {
        showError("Please enter your full name.");
        return;
    }

    if (!data.job_description) {
        showError("Please select a job role or enter a job description.");
        return;
    }

    hideError();
    document.getElementById("result").classList.add("hidden");
    document.getElementById("loading").classList.remove("hidden");

    try {
        const response = await fetch("/generate", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(data)
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Something went wrong.");
        }

        generatedResume = result;
        const matchingResume = getSavedResumes().find(item =>
            item.data?.name === data.name &&
            (item.data?.target_role || item.data?.job_description || "General") === (data.target_role || data.job_description || "General")
        );
        if (matchingResume) {
            matchingResume.generated = result;
            setSavedResumes(getSavedResumes().map(item => item.id === matchingResume.id ? matchingResume : item));
            renderSavedResumes();
        }
        renderGeneratedResume(generatedResume);

    } catch (error) {
        console.error(error);
        showError(error.message);
    } finally {
        document.getElementById("loading").classList.add("hidden");
    }
}


// ========================================================
// DOWNLOAD PDF
// ========================================================

async function downloadResume() {
    if (!generatedResume) {
        showError("Please generate the resume first.");
        return;
    }

    try {
        const response = await fetch("/download", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(generatedResume)
        });

        if (!response.ok) {
            throw new Error("Could not create PDF.");
        }

        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = "AI_Resume.pdf";
        document.body.appendChild(link);
        link.click();
        link.remove();
        window.URL.revokeObjectURL(url);

    } catch (error) {
        console.error(error);
        showError(error.message);
    }
}

async function downloadResumeDocx() {
    if (!generatedResume) {
        showError("Please generate the resume first.");
        return;
    }

    try {
        const response = await fetch("/download/docx", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(generatedResume)
        });
        if (!response.ok) {
            const result = await response.json().catch(() => ({}));
            throw new Error(result.error || "Could not create the Word document.");
        }

        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = "AI_Resume.docx";
        document.body.appendChild(link);
        link.click();
        link.remove();
        window.URL.revokeObjectURL(url);
    } catch (error) {
        console.error(error);
        showError(error.message);
    }
}


// ========================================================
// LIVE PREVIEW & HELPERS
// ========================================================

function updateLivePreview() {
    const getValue = (id, fallback) => {
        const el = document.getElementById(id);
        const val = el ? el.value.trim() : "";
        return val || fallback;
    };

    const preview = document.getElementById("livePreview");
    if (!preview) return;

    const templateSelect = document.getElementById("template");
    const template = templateSelect ? templateSelect.value : "classic";
    const templateName = template.charAt(0).toUpperCase() + template.slice(1);

    const templateLabel = document.getElementById("previewTemplateLabel");
    if (templateLabel) {
        templateLabel.innerText = `${templateName} template`;
    }

    preview.className = `resume-preview ${template}`;

    const summary = generatedResume?.summary || getValue("summary", "Your professional summary will appear here.");
    const projects = generatedResume?.projects?.map(p => `${p.title}: ${p.description}`).join(" ") || getValue("projects", "Add projects to see them here.");
    const skills = generatedResume?.skills?.join(", ") || getValue("skills", "Add skills to see them here.");
    const certifications = generatedResume?.certifications?.join(" • ") || getValue("certifications", "Add certifications to see them here.");

    document.getElementById("previewName").innerText = getValue("name", "Your Name");

    const contactParts = ["email", "phone", "linkedin", "github"]
        .map(id => {
            const el = document.getElementById(id);
            return el ? el.value.trim() : "";
        })
        .filter(Boolean);

    document.getElementById("previewContact").innerText = contactParts.length > 0 ? contactParts.join(" | ") : "Add your contact details";
    const extracurricular = getValue("extracurricular", "Add extracurricular activities to see them here.");
    const languages = getValue("languages", "Add languages to see them here.");

    document.getElementById("previewSummary").innerText = summary;
    document.getElementById("previewSkills").innerText = skills;
    document.getElementById("previewEducation").innerText = getValue("education", "Add your education details.");
    document.getElementById("previewProjects").innerText = projects;
    document.getElementById("previewCertifications").innerText = certifications;
    document.getElementById("previewExtracurricular").innerText = extracurricular;
    document.getElementById("previewLanguages").innerText = languages;
    updateResumeChecklist();
}

function updateResumeChecklist() {
    const list = document.getElementById("checklistItems");
    if (!list) return;

    const value = (id) => document.getElementById(id)?.value.trim() || "";
    const profileName = value("name");
    const contact = value("email") || value("phone");
    const summary = generatedResume?.summary || value("summary");
    const skills = generatedResume?.skills?.length ? generatedResume.skills : value("skills").split(/[,\n]/).map(item => item.trim()).filter(Boolean);
    const education = value("education");
    const projects = generatedResume?.projects?.length ? generatedResume.projects : value("projects").split(/\n+/).map(item => item.trim()).filter(Boolean);
    const jobDetails = value("job_description");
    const detailText = [
        ...projects.map(project => typeof project === "string" ? project : `${project.title || ""} ${project.description || ""}`),
        value("experience")
    ].join(" ");
    const hasMetrics = /\b\d+(?:[.,]\d+)?%?\b/.test(detailText);

    const checks = [
        { label: "Name added", complete: Boolean(profileName), advice: "Add your full name." },
        { label: "Contact detail added", complete: Boolean(contact), advice: "Add an email address or phone number." },
        { label: "Professional summary added", complete: Boolean(summary), advice: "Add a short, role-focused professional summary." },
        { label: "At least 3 skills listed", complete: skills.length >= 3, advice: "List at least three relevant skills." },
        { label: "Education added", complete: Boolean(education), advice: "Add your education or relevant training." },
        { label: "Project or experience details added", complete: projects.length > 0 || Boolean(value("experience")), advice: "Add a project, internship, or work experience." },
        { label: "Target job details added", complete: Boolean(jobDetails), advice: "Add a target job description for tailored ATS feedback." }
    ];

    const completeCount = checks.filter(check => check.complete).length;
    const score = document.getElementById("checklistScore");
    const summaryNode = document.getElementById("checklistSummary");
    const tip = document.getElementById("checklistTip");
    if (score) score.textContent = `${completeCount}/${checks.length}`;
    if (summaryNode) {
        summaryNode.textContent = completeCount === checks.length
            ? "Core sections are ready. Review the suggestions below before applying."
            : `${completeCount} of ${checks.length} key resume checks complete.`;
    }
    list.innerHTML = checks.map(check => `
        <li class="${check.complete ? "checklist-complete" : "checklist-incomplete"}">
            <span aria-hidden="true">${check.complete ? "✓" : "○"}</span>
            <span>${escapeHTML(check.complete ? check.label : check.advice)}</span>
        </li>
    `).join("");
    if (tip) {
        tip.textContent = hasMetrics
            ? "Good: your project or experience includes a measurable result. Keep figures accurate and verifiable."
            : "Tip: where accurate, include measurable outcomes in project or experience descriptions. Never invent numbers.";
    }
}

function resetForm() {
    document.querySelectorAll("input, textarea").forEach(field => field.value = "");
    const roleSelect = document.getElementById("job_role");
    if (roleSelect) roleSelect.value = "";

    const templateSelect = document.getElementById("template");
    if (templateSelect) templateSelect.value = "classic";

    generatedResume = null;

    document.getElementById("result").classList.add("hidden");
    document.getElementById("loading").classList.add("hidden");
    hideError();

    updateLivePreview();
}

function showError(message) {
    const errorDiv = document.getElementById("error");
    if (errorDiv) {
        errorDiv.innerText = message;
        errorDiv.classList.remove("hidden");
    }
}

function hideError() {
    const errorDiv = document.getElementById("error");
    if (errorDiv) {
        errorDiv.classList.add("hidden");
    }
}

function escapeHTML(text) {
    if (!text) return "";
    return String(text)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

// Attach listeners
document.querySelectorAll("input, textarea, select").forEach(field => {
    field.addEventListener("input", updateLivePreview);
    field.addEventListener("change", updateLivePreview);
});

// Initialize on load
renderSavedResumes();
refreshAuthState();
applyPendingImportedProfile();
const pendingGeneratedResume = sessionStorage.getItem("resume_generator_pending_generated");
if (pendingGeneratedResume && document.getElementById("name")) {
    try {
        generatedResume = JSON.parse(pendingGeneratedResume);
        sessionStorage.removeItem("resume_generator_pending_generated");
        renderGeneratedResume(generatedResume);
    } catch (error) {
        sessionStorage.removeItem("resume_generator_pending_generated");
    }
}
applySharedResume();
updateLivePreview();
