// Test-only CPython prompt parser. Never link this into a Coral executable.
// The installed shared library hides _PyParser_ASTFromFile. Link against
// the pinned source build and use its Lib directory under isolated config.
#define Py_BUILD_CORE
#include <Python.h>
#include <errcode.h>
#include <pycore_parser.h>

#if PY_VERSION_HEX != 0x030c10f0
#error "require CPython 3.12.16 final"
#endif

static int session(void) {
    PyObject *ast = PyImport_ImportModule("ast");
    PyObject *name = PyUnicode_FromString("<stdin>");
    if (!ast || !name) return 1;
    for (;;) {
        PyArena *arena = _PyArena_New();
        if (!arena) return 1;
        PyCompilerFlags flags = _PyCompilerFlags_INIT;
        int err = 0;
        mod_ty root = _PyParser_ASTFromFile(stdin, name, "utf-8", Py_single_input,
                                            ">", "+", &flags, &err, arena);
        // Delimit the actual primary and continuation requests on stderr.
        fputc(';', stderr);
        long offset = ftell(stdin);
        if (offset < 0) return 1;
        if (root) {
            PyObject *tree = PyAST_mod2obj(root);
            if (!tree) return 1;
            PyObject *dump = PyObject_CallMethod(ast, "dump", "OOO", tree, Py_True, Py_True);
            if (!dump) return 1;
            const char *text = PyUnicode_AsUTF8(dump);
            if (!text) return 1;
            printf("%ld\t%s\n", offset, text);
            Py_DECREF(dump);
            Py_DECREF(tree);
        } else if (err == E_EOF) {
            PyErr_Clear();
            printf("%ld\tE_EOF\n", offset);
            _PyArena_Free(arena);
            break;
        } else if (PyErr_ExceptionMatches(PyExc_SyntaxError)) {
            PyErr_Clear();
            printf("%ld\tSyntaxError\n", offset);
        } else {
            return 1;
        }
        _PyArena_Free(arena);
    }
    Py_DECREF(name);
    Py_DECREF(ast);
    return 0;
}

int main(int argc, char **argv) {
    if (argc != 2) return 2;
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
    int result = session();
    if (PyErr_Occurred()) PyErr_Print();
    if (Py_FinalizeEx() < 0) return 1;
    return result;
}
