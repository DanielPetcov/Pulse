const getUsersButton = document.getElementById("getUsersButton");
const createUserForm = document.getElementById("createUserForm");
const usersList = document.getElementById("usersList");

getUsersButton.addEventListener("click", getUsers);
createUserForm.addEventListener("submit", createUser);

function createUserEntity(id, username) {
  const groupElement = document.createElement("div");
  groupElement.className = "user-entry";

  const idElement = document.createElement("div");
  idElement.className = "user-entry-id";
  idElement.textContent = `Id: ${id}`;

  const usernameElement = document.createElement("div");
  usernameElement.className = "user-entry-username";
  usernameElement.textContent = `Username: ${username}`;

  groupElement.appendChild(idElement);
  groupElement.appendChild(usernameElement);

  return groupElement;
}

async function getUsers() {
  const result = await fetch("/api/users");

  if (!result.ok) {
    usersList.textContent = "Response was not ok";
    return;
  }

  try {
    const data = await result.json();

    usersList.replaceChildren();

    if (!Array.isArray(data)) {
      usersList.textContent = "Invalid data type";
      return;
    }

    if (data.length === 0) {
      usersList.textContent = "There are no users";
    }

    data.sort((a, b) => a.id - b.id);

    for (const user of data) {
      const entry = createUserEntity(user.id, user.username);
      usersList.append(entry);
    }
  } catch (e) {
    usersList.textContent = "An error occured on the server";
    console.error(e);
  }
}

async function createUser(event) {
  event.preventDefault();

  const usernameInput = document.getElementById("usernameInput");
  if (usernameInput.value.trim().length === 0) {
    usernameInput.value = "";
    return;
  }

  try {
    const result = await fetch("/api/users", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ username: usernameInput.value }),
    });

    const data = await result.json();

    if (data.id) {
      await getUsers();
    }
  } catch (e) {
    console.error(e);
  }

  usernameInput.value = "";
}
