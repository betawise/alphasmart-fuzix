/* Assembly entry/exit code uses these exact offsets. Fail the build on drift. */
#include <kernel.h>
#include <kdata.h>
#define OFF(t,f) __builtin_offsetof(t,f)
_Static_assert(sizeof(void *)==4 && sizeof(int)==4,"32-bit 68K ABI");
_Static_assert(OFF(struct u_data,u_ptab)==0,"udata ptab");
_Static_assert(OFF(struct u_data,u_insys)==8,"udata insys");
_Static_assert(OFF(struct u_data,u_syscall_sp)==10,"udata syscall stack");
_Static_assert(OFF(struct u_data,u_retval)==14,"udata retval");
_Static_assert(OFF(struct u_data,u_error)==18,"udata errno");
_Static_assert(OFF(struct u_data,u_argn)==26,"udata arg1");
_Static_assert(OFF(struct u_data,u_codebase)==54,"udata codebase");
_Static_assert(OFF(struct p_tab,p_udata)==26,"ptab udata");
_Static_assert(sizeof(u_block)==CONFIG_STACKSIZE,"udata plus kernel stack");
