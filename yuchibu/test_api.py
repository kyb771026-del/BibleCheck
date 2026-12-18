#!/usr/bin/env python3
# 유치부 일지 서버 실제 검증 스크립트
# 사용법: python3 test_api.py https://script.google.com/macros/s/XXXX/exec
# - 사용 신청 → 승인 전 차단 → 관리자 승인 → A 저장 → B 조회/변경 → 충돌 감지 → 변경 기록 확인
# - 끝나면 Apps Script 편집기에서 resetData_() 를 한 번 실행해 테스트 데이터를 지울 것.
import json
import sys
import urllib.request
import urllib.error

URL = sys.argv[1] if len(sys.argv) > 1 else ''
if not URL.endswith('/exec'):
    print('웹 앱 URL(.../exec)을 인자로 주세요')
    sys.exit(1)

ADMIN_PW = sys.argv[2] if len(sys.argv) > 2 else ''
if not ADMIN_PW:
    print('관리자 비밀번호를 두 번째 인자로 주세요: python3 test_api.py <URL> <관리자비밀번호>')
    sys.exit(1)
DATE = '2026-12-14'
A = ('테스트선생A', '1234')
B = ('테스트선생B', '5678')


def call(action, **kw):
    body = json.dumps(dict(action=action, **kw)).encode('utf-8')
    req = urllib.request.Request(URL, data=body, headers={'Content-Type': 'text/plain;charset=utf-8'})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(r.read().decode('utf-8'))


def show(label, res):
    print(f'- {label}: {json.dumps(res, ensure_ascii=False)[:400]}')


def sample(name, extra_leader=''):
    return {
        'date': DATE, 'recorder': name,
        's1': {'leader': extra_leader or '김교사', 'prayer': '', 'preacher': '이전도사', 'song': '주님 큰 영광', 'songLeader': '', 'scripture': '마태복음 1:21', 'sermonTitle': '구원하시는 예수'},
        'classes': [
            {'name': '7세반', 'rm': '3', 'rf': '2', 'am': '3', 'af': '2', 'verse': '마태복음 1:21', 'note': '', 'vauto': False},
            {'name': '6세반', 'rm': '2', 'rf': '3', 'am': '2', 'af': '3', 'verse': '마태복음 1:21', 'note': '', 'vauto': False},
            {'name': '5세반', 'rm': '', 'rf': '', 'am': '', 'af': '', 'verse': '', 'note': '', 'vauto': False},
            {'name': '4세반', 'rm': '', 'rf': '', 'am': '', 'af': '', 'verse': '', 'note': '', 'vauto': False},
            {'name': '3세이하반', 'rm': '', 'rf': '', 'am': '', 'af': '', 'verse': '', 'note': '', 'vauto': False},
            {'name': '그외 반', 'rm': '', 'rf': '', 'am': '', 'af': '', 'verse': '', 'note': '', 'vauto': False},
        ],
        'tp': {'tm': '2', 'tf': '4', 'pm': '', 'pf': '', 'note': '', 'o1': '12000', 'o2': '5000', 'o3': ''},
        'lastVerse': '마태복음 1:21',
        'special': '○ 율동 연습', 'notice': '○ 다음 주 성탄 발표',
    }


print('0) 서버 응답 확인')
req = urllib.request.Request(URL)
with urllib.request.urlopen(req, timeout=60) as r:
    print('   doGet:', r.read().decode('utf-8')[:200])

print('1) 사용 신청(대기) — A, B')
show('A 신청', call('requestAccess', name=A[0], pin=A[1]))
show('B 신청', call('requestAccess', name=B[0], pin=B[1]))

print('2) 승인 전에는 아무것도 못 봐야 함')
show('A 로그인(대기)', call('login', name=A[0], pin=A[1]))
show('토큰 없이 listRecords', call('listRecords', token=''))
show('엉터리 토큰 listRecords', call('listRecords', token='fake'))
show('엉터리 토큰 saveRecord', call('saveRecord', token='fake', date=DATE, data=sample('x'), version=0))

print('3) 관리자 로그인 + 승인')
adm = call('adminLogin', pin=ADMIN_PW)
show('adminLogin', adm)
atok = adm.get('adminToken', '')
users = call('adminListUsers', adminToken=atok)
print('   사용자 수:', len(users.get('users', [])), '/ 대기:', users.get('pending'))
for u in users.get('users', []):
    if u['name'] in (A[0], B[0]):
        show('승인', call('adminSetUser', adminToken=atok, user_id=u['user_id'], act='approve'))

print('4) A 로그인 후 작성 → 저장')
ra = call('login', name=A[0], pin=A[1])
show('A 로그인', {k: v for k, v in ra.items() if k != 'token'})
ta = ra.get('token', '')
s1 = call('saveRecord', token=ta, date=DATE, data=sample(A[0]), version=0)
show('A 저장', s1)

print('5) B 로그인 → 조회(공동 사용) + 변경 기록')
rb = call('login', name=B[0], pin=B[1])
tb = rb.get('token', '')
show('B 목록', call('listRecords', token=tb))
show('B가 본 기록', call('getRecord', token=tb, date=DATE))
h = call('listHistory', token=tb)
show('B가 본 변경 기록', h)

print('6) B가 수정 → 2번째 이력, A가 옛 버전으로 저장하면 충돌')
s2 = call('saveRecord', token=tb, date=DATE, data=sample(B[0], '박교사'), version=s1.get('version', 1))
show('B 수정', s2)
show('A가 옛 버전으로 저장(충돌 기대)', call('saveRecord', token=ta, date=DATE, data=sample(A[0]), version=s1.get('version', 1)))
h2 = call('listHistory', token=ta)
show('변경 기록(2건 기대)', h2)
if h2.get('history'):
    hid = h2['history'][-1]['history_id']
    show('이력 상세', call('getHistoryDetail', token=ta, history_id=hid))

print('\n검증 끝. Apps Script 편집기에서 resetData_() 를 실행해 테스트 데이터를 지우세요.')
