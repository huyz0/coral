// Test-only generated parser trace. Arguments after the trusted Lib
// directory are source strings for isolated parsing. Never execute them.
#include <Python.h>
#include <pycore_parser.h>

#if PY_VERSION_HEX != 0x030c10f0
#error "require CPython 3.12.16 final"
#endif

int main(int argc, char **argv) {
    if (argc < 3) return 2;
    PyConfig config;
    PyConfig_InitIsolatedConfig(&config);
    config.site_import = 0;
    config.write_bytecode = 0;
    config.module_search_paths_set = 1;
    wchar_t *lib = Py_DecodeLocale(argv[1], NULL);
    if (!lib) return 2;
    PyStatus status = PyWideStringList_Append(&config.module_search_paths, lib);
    PyMem_RawFree(lib);
    if (PyStatus_Exception(status)) Py_ExitStatusException(status);
    status = Py_InitializeFromConfig(&config);
    PyConfig_Clear(&config);
    if (PyStatus_Exception(status)) Py_ExitStatusException(status);
    PyObject *name = PyUnicode_FromString("<trial>");
    if (!name) return 1;
    for (int i = 2; i < argc; i++) {
        PyArena *arena = _PyArena_New();
        if (!arena) return 1;
        PyCompilerFlags flags = _PyCompilerFlags_INIT;
        flags.cf_flags = PyCF_ONLY_AST;
        mod_ty root = _PyParser_ASTFromString(argv[i], name, Py_file_input, &flags, arena);
        if (!root) {
            if (!PyErr_ExceptionMatches(PyExc_SyntaxError)) {
                PyErr_Print();
                return 1;
            }
            PyObject *error = PyErr_GetRaisedException();
            PyObject *message = PyObject_GetAttrString(error, "msg");
            if (!message) return 1;
            const char *text = PyUnicode_AsUTF8(message);
            if (!text) return 1;
            printf("%s\n", text);
            Py_DECREF(message);
            Py_DECREF(error);
        } else {
            puts("valid");
        }
        fputc('\n', stderr);
        _PyArena_Free(arena);
    }
    Py_DECREF(name);
    return Py_FinalizeEx() < 0;
}
