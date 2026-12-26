// Command thoth is the native entry point for signed Linux and macOS bundles.
// Sol verifies the platform executable, starts it in the installed directory
// and supervises the same PID after exec. No installer or interpreter download.
package main

import (
	"fmt"
	"os"
	"os/exec"
	"syscall"
)

func main() {
	python, err := exec.LookPath("python3")
	if err == nil {
		// Ignore PYTHONPATH and user packages. Keep the signed app tree read-only.
		err = syscall.Exec(python, []string{python, "-E", "-s", "-B", "./host.py"}, os.Environ())
	}
	fmt.Fprintln(os.Stderr, "Thoth requires Python 3.11+ on the host:", err)
	os.Exit(1)
}
