// ============================================================
// home.js - Home Page JavaScript
//
// Forces the room code input to uppercase as the user types.
// The server also converts it, but doing it here gives instant
// visual feedback.
// ============================================================

$(document).ready(function () {

    // Convert whatever the user types into the room code box to uppercase
    $("#room_code").on("input", function () {
        var cursor_position = this.selectionStart;
        $(this).val($(this).val().toUpperCase());
        // Restore the cursor position after the value change
        this.setSelectionRange(cursor_position, cursor_position);
    });

});
