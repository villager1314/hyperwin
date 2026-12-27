/* Explicit user action. UTC is independent of the zone's current DST offset. */
static BOOL applyZone(const WCHAR *key) {
    DYNAMIC_TIME_ZONE_INFORMATION tz;
    for(DWORD i=0;EnumDynamicTimeZoneInformation(i,&tz)==ERROR_SUCCESS;i++){
        if(_wcsicmp(tz.TimeZoneKeyName,key))continue;
        TOKEN_PRIVILEGES grant={0},saved={0};
        DWORD bytes=0;
        HANDLE token;
        if(!OpenProcessToken(GetCurrentProcess(),TOKEN_QUERY|TOKEN_ADJUST_PRIVILEGES,&token))return FALSE;
        grant.PrivilegeCount=1;
        grant.Privileges[0].Attributes=SE_PRIVILEGE_ENABLED;
        BOOL ok=FALSE;
        if(LookupPrivilegeValueW(NULL,L"SeTimeZonePrivilege",&grant.Privileges[0].Luid) &&
            AdjustTokenPrivileges(token,FALSE,&grant,sizeof saved,&saved,&bytes) && GetLastError()==ERROR_SUCCESS){
            tz.DynamicDaylightTimeDisabled=FALSE;
            ok=SetDynamicTimeZoneInformation(&tz);
            AdjustTokenPrivileges(token,FALSE,&saved,0,NULL,NULL);
        }
        CloseHandle(token);
        return ok;
    }
    return FALSE;
}
static BYTE clock16(const BYTE *p,DWORD len){
    ULONGLONG ms;FILETIME ft;SYSTEMTIME st; WCHAR key[128]={0};
    if(len<8 || len>262 || (len&1))return 0;
    memcpy(&ms,p,8);
    if(ms<1577836800000ULL || ms>4102444800000ULL)return 0;
    memcpy(key,p+8,len-8);
    ms=(ms+11644473600000ULL)*10000;
    memcpy(&ft,&ms,8);
    if(!FileTimeToSystemTime(&ft,&st) || !SetSystemTime(&st))return 0;
    return key[0] && applyZone(key)?1:2;
}
