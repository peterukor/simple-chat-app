// ============================================================
// chat.js - Chat Room JavaScript
//
// This file handles three things:
//   1. Sending messages when the form is submitted
//   2. Polling the server every 1.5 seconds for new messages
//   3. Updating the member list in the sidebar
//
// ROOM_CODE, MY_USERNAME, and LAST_MESSAGE_ID are injected
// into the page by Flask in chat.html before this script runs.
// ============================================================

// Tracks the id of the most recent message we have received.
// The poller sends this to the server so it only gets NEW messages.
var lastMessageId = LAST_MESSAGE_ID;


// ---------------------------------------------------------------
// Helper: Build the HTML for a single message bubble
// ---------------------------------------------------------------

/**
 * Build an HTML string for one chat message.
 *
 * @param {object} msg - Object with: username, content, sent_at, id
 * @returns {string} HTML string ready to append to the message area
 */
function buildMessageHtml(msg) {

    // Trim the ISO timestamp to just "YYYY-MM-DD HH:MM"
    var time = msg.sent_at.substring(0, 16).replace("T", " ");

    if (msg.username === "System") {
        // System notifications (joined/left) get a simple centered style
        return '<div class="system-message">' + escapeHtml(msg.content) + '</div>';
    }

    if (msg.username === MY_USERNAME) {
        // My own message — appears on the right
        return (
            '<div class="message message-mine">' +
                '<div class="message-bubble">' + escapeHtml(msg.content) + '</div>' +
                '<div class="message-meta">' + time + '</div>' +
            '</div>'
        );
    }

    // Someone else's message — appears on the left with their name above
    return (
        '<div class="message message-theirs">' +
            '<div class="message-author">' + escapeHtml(msg.username) + '</div>' +
            '<div class="message-bubble">' + escapeHtml(msg.content) + '</div>' +
            '<div class="message-meta">' + time + '</div>' +
        '</div>'
    );
}


/**
 * Escape special HTML characters to prevent XSS.
 * (e.g. <script> becomes &lt;script&gt;)
 *
 * @param {string} text - Raw text that might contain HTML characters
 * @returns {string} Safe text
 */
function escapeHtml(text) {
    return $("<div>").text(text).html();
}


// ---------------------------------------------------------------
// Helper: Scroll the message area to the bottom
// ---------------------------------------------------------------

/**
 * Scroll the message list all the way down so the newest message is visible.
 * We only auto-scroll if the user is already near the bottom — if they
 * scrolled up to read old messages, we don't want to yank them down.
 */
function scrollToBottom() {
    var area       = document.getElementById("messageArea");
    var near_bottom = area.scrollHeight - area.scrollTop - area.clientHeight < 100;

    if (near_bottom) {
        area.scrollTop = area.scrollHeight;
    }
}


// ---------------------------------------------------------------
// Helper: Rebuild the member list in the sidebar
// ---------------------------------------------------------------

/**
 * Update the sidebar member list and count.
 *
 * @param {string[]} members - Array of usernames currently in the room
 */
function updateMemberList(members) {
    var list_html = "";

    members.forEach(function (name) {
        if (name === MY_USERNAME) {
            list_html +=
                '<li class="member-item member-you">' +
                    escapeHtml(name) +
                    ' <span class="badge-you">you</span>' +
                '</li>';
        } else {
            list_html += '<li class="member-item">' + escapeHtml(name) + '</li>';
        }
    });

    $("#memberList").html(list_html);
    $("#memberCount").text(members.length);
}


// ---------------------------------------------------------------
// Sending Messages
// ---------------------------------------------------------------

$(document).ready(function () {

    // Scroll to the bottom when the page first loads so
    // the most recent message is visible immediately
    var message_area = document.getElementById("messageArea");
    message_area.scrollTop = message_area.scrollHeight;

    // Handle send form submit (clicking Send or pressing Enter)
    $("#messageForm").on("submit", function (event) {
        event.preventDefault();

        var input   = $("#messageInput");
        var content = input.val().trim();

        if (!content) {
            return;
        }

        // Disable the input briefly to prevent double-sends
        input.prop("disabled", true);

        $.ajax({
            url:         "/rooms/" + ROOM_CODE + "/messages",
            type:        "POST",
            data:        { content: content },
            success: function (response) {
                if (response.success) {
                    // Clear the input so the user can type the next message
                    input.val("");

                    // Append the sent message right away (no need to wait for the next poll)
                    var new_html = buildMessageHtml(response.message);
                    $("#messageArea").append(new_html);

                    // Update the "last seen" id so the poller doesn't fetch this message again
                    lastMessageId = response.message.id;

                    // Scroll down to show the new message
                    message_area.scrollTop = message_area.scrollHeight;
                } else {
                    alert("Could not send message: " + (response.error || "Unknown error"));
                }
            },
            error: function () {
                alert("Connection error. Please check your network and try again.");
            },
            complete: function () {
                // Re-enable the input whether the request succeeded or failed
                input.prop("disabled", false);
                input.focus();
            }
        });
    });


    // ---------------------------------------------------------------
    // Polling for New Messages
    // Runs every 1500 milliseconds (1.5 seconds).
    // Asks the server for any messages newer than lastMessageId.
    // ---------------------------------------------------------------

    function pollForMessages() {
        $.ajax({
            url:     "/rooms/" + ROOM_CODE + "/messages",
            type:    "GET",
            data:    { since: lastMessageId },
            success: function (response) {

                // If there are new messages, append them all
                if (response.messages && response.messages.length > 0) {
                    response.messages.forEach(function (msg) {
                        var new_html = buildMessageHtml(msg);
                        $("#messageArea").append(new_html);
                        lastMessageId = msg.id;
                    });
                    scrollToBottom();
                }

                // Always update the member list (someone may have joined or left)
                if (response.members) {
                    updateMemberList(response.members);
                }
            },
            error: function () {
                // Silently ignore network errors during polling —
                // the next poll attempt will happen in 1.5 seconds anyway
            }
        });
    }

    // Start polling immediately when the page loads, then repeat every 1.5 seconds
    pollForMessages();
    setInterval(pollForMessages, 1500);


    // ---------------------------------------------------------------
    // Copy Room Code to Clipboard
    // Clicking the room code copies it so the user can share it easily
    // ---------------------------------------------------------------

    $("#roomCode").on("click", function () {
        var code = $(this).text().trim();

        navigator.clipboard.writeText(code).then(function () {
            $("#copyHint").text("Copied!").css("color", "#e94560");
            setTimeout(function () {
                $("#copyHint").text("Click code to copy").css("color", "");
            }, 2000);
        }).catch(function () {
            // Clipboard API not available — show the code in a prompt instead
            prompt("Copy this room code to share:", code);
        });
    });

});
