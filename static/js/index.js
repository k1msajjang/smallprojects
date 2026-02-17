// ==== Fetch / API Request handler func ====
async function apiHandler(url, method = "GET", body = null) {
    method = method.toUpperCase();

    if (!url) {
        throw new Error("Please provide a valid URL");
    }

    let option = {
        method,
        headers: {
            "Accept": "application/json"
        }
    };

    if (method !== "GET") {
        option.headers["Content-Type"] = "application/json";

        if (body == null) {
            throw new Error("No data provided");
        }

        option.body = JSON.stringify(body);
    }

    const res = await fetch(url, option);

    if (!res.ok) {
        throw new Error("Request Failed");
    }

    const type = res.headers.get("content-type");

    if (!type || !type.includes("application/json")) {
        throw new Error("Invalid response.");
    }

    return await res.json();
}

document.addEventListener("DOMContentLoaded", function () {

    // ===== REGISTER =====
    const formRegist = document.getElementById("formregist");

    if (formRegist) {
        formRegist.addEventListener("submit", async function (e) {
            e.preventDefault();

            try {
                const userregist = {
                    username: document.getElementById("username").value.trim(),
                    password: document.getElementById("password").value,
                    dob: document.getElementById("dob").value,
                };

                if (!userregist.username || !userregist.password || !userregist.dob) {
                    alert("Please fill all fields");
                    return;
                }

                if (userregist.password.length <= 6) {
                    alert("Password must be more than 6 characters.");
                    return;
                }

                const data = await apiHandler("/regist", "POST", userregist);

                if (!data || !data.message || !data.redirect) {
                    alert("Server response error.");
                    return;
                }

                alert(data.message);
                window.location.href = data.redirect;

            } catch (err) {
                alert(err.message || "Register Failed");
            }
        });
    }

    // ===== LOGIN =====
    const formLogin = document.getElementById("formlogin");

    if (formLogin) {
        formLogin.addEventListener("submit", async function (e) {
            e.preventDefault();

            try {
                const usrcredent = {
                    username: document.getElementById("userlogin").value.trim(),
                    userpass: document.getElementById("pwlogin").value
                };

                if (!usrcredent.username || !usrcredent.userpass) {
                    alert("Please fill all fields");
                    return;
                }

                const data = await apiHandler("/login", "POST", usrcredent);

                if (!data || !data.message || !data.redirect) {
                    alert("Login failed.");
                    return;
                }

                alert(data.message);
                window.location.href = data.redirect;

            } catch (err) {
                alert(err.message || "Login Failed");
            }
        });
    }

    // ===== NOTES FUNCTIONS =====

    async function loadNotes() {
        try {
            const data = await apiHandler("/notes");

            // ✅ FIXED: Correct response structure check
            if (!data || !Array.isArray(data.notes)) {
                alert("Invalid server response.");
                return;
            }

            const table = document.getElementById("notes");
            if (!table) return;

            table.innerHTML = "";

            data.notes.forEach(note => {
                table.innerHTML += `
                    <tr>
                        <td><input type="checkbox" value="${note.note_id}"></td>
                        <td>${note.title}</td>
                        <td>${note.content}</td>
                        <td>${note.created_at}</td>
                    </tr>`;
            });

        } catch (err) {
            alert(err.message || "Failed to load notes.");
        }
    }

    // ==== CREATE ====
    const crnote = document.getElementById("crbt");

    if (crnote) {
        crnote.addEventListener("click", async function (e) {
            e.preventDefault();

            try {
                const title = document.getElementById("title").value.trim();
                const content = document.getElementById("content").value.trim();

                if (!title || !content) {
                    alert("Please fill all the fields.");
                    return;
                }

                const data = await apiHandler("/notes", "POST", { title, content });

                if (!data || !data.message) {
                    alert("Create failed.");
                    return;
                }

                alert(data.message);
                loadNotes();

            } catch (err) {
                alert(err.message || "Note was not created.");
            }
        });
    }

    // ==== DELETE ====
    const delnote = document.getElementById("delbt");

    if (delnote) {
        delnote.addEventListener("click", async function (e) {
            e.preventDefault();

            try {
                const ids = [...document.querySelectorAll("input[type=checkbox]:checked")]
                    .map(cb => Number(cb.value));

                if (!ids.length) {
                    alert("Select a note.");
                    return;
                }

                const data = await apiHandler("/notes", "DELETE", { ids });

                if (!data || !data.message) {
                    alert("Delete failed.");
                    return;
                }

                alert(data.message);
                loadNotes();

            } catch (err) {
                alert(err.message || "Delete failed.");
            }
        });
    }

    // ==== UPDATE ====
    const upnote = document.getElementById("upbt");

    if (upnote) {
        upnote.addEventListener("click", async function (e) {
            e.preventDefault();

            try {
                const noteid = [...document.querySelectorAll("input[type=checkbox]:checked")]
                    .map(cb => Number(cb.value));

                if (!noteid.length) {
                    alert("Please select note(s) to update.");
                    return;
                }

                const content = document.getElementById("update_content").value.trim();

                if (!content) {
                    alert("Update content missing.");
                    return;
                }

                const data = await apiHandler("/notes", "PUT", { noteid, content });

                if (!data || !data.message) {
                    alert("Update failed.");
                    return;
                }

                alert(data.message);
                loadNotes();

            } catch (err) {
                alert(err.message || "Update failed.");
            }
        });
    }

    // Load notes if table exists
    if (document.getElementById("notes")) {
        loadNotes();
    }

});
