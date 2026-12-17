/* S8 small C fuzz target: booking-room request parser.
 *
 * This is NOT production code from exp4/project. It is a standalone native
 * harness used to exercise AFL++ on a small C target when the self-developed
 * Python/Tkinter/SQLite project cannot be directly instrumented by AFL++ in
 * the available WSL route. Input format mimics a small booking query:
 *   room=101&nights=2
 * The parser intentionally contains a classic stack-buffer overflow so the
 * fuzz run can produce and reproduce a crash input for this experiment.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(void) {
    char input[128];
    if (fgets(input, sizeof(input), stdin) == NULL) {
        return 0;
    }

    char *room = strstr(input, "room=");
    if (room != NULL) {
        room += 5;
        char value[64];
        size_t n = 0;
        while (*room != '\0' && *room != '&' && *room != '\n' &&
               *room != '\r' && n < sizeof(value) - 1) {
            value[n++] = *room++;
        }
        value[n] = '\0';
        if (n > 0) {
            /* BUG: no check that n fits in room_no (CWE-120/CWE-121). */
            char room_no[4];
            strcpy(room_no, value);
            printf("room=%s\n", room_no);
        }
    }

    char *nights = strstr(input, "nights=");
    if (nights != NULL) {
        nights += 7;
        int count = atoi(nights);
        printf("nights=%d\n", count);
    }
    return 0;
}
