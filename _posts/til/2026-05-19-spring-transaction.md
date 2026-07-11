---
layout: post
title: "트랜잭션 (Transaction)"
date: 2026-05-19 00:00:00 +0900
permalink: /blog/spring-transaction/
tags: ["spring", "backend"]
source_path: "spring/transaction.md"
last_modified_at: 2026-05-19
math: false
---

---

## 1. 트랜잭션 기본 구조

트랜잭션은 "하나의 업무 단위"를 원자적으로 처리하기 위한 메커니즘. 중간에 하나라도 실패하면 전체 취소(rollback), 전부 성공하면 저장(commit).

```
[회원 삭제 업무]
1. aDao.deleteByMno(mno)  ← 주소 먼저 삭제
2. mDao.delete(mno)        ← 회원 삭제

→ 1번 성공 후 2번 실패 시, 1번도 rollback 되어야 데이터 일관성 유지
```

**Connection과의 관계:** commit/rollback은 `Connection` 소속 메서드. 하나의 업무는 하나의 Connection 안에서 처리되어야 하며, Service 레이어가 트랜잭션 시작점이 되어 Connection을 관리. Repository(DAO)는 그 Connection을 주입받아 사용.

---

## 2. Spring `@Transactional` — 선언적 트랜잭션

직접 `connection.commit()` / `connection.rollback()` 코드를 쓰는 대신, `@Transactional` 선언만으로 처리:

```java
// BasicMemberService.java
@Transactional
public void delete(int mno) {
    aDao.deleteByMno(mno);
    mDao.delete(mno);
}
```

### 내부 동작 — Proxy 기반 AOP

Spring은 `@Transactional`이 붙은 Bean을 감싸는 Proxy 객체를 자동 생성:

```
외부 → [Proxy 객체 (Spring 자동 생성)]
             ↓ 트랜잭션 시작
        [실제 Service.delete() 실행]
             ↓ 정상 종료        → commit
             ↓ RuntimeException → rollback
```

`PlatformTransactionManager`가 DB 접근 기술(JDBC, JPA 등)에 따라 실제 트랜잭션 처리를 담당. 코드는 추상화 레벨에서 동일하게 작성 가능.

### 예외 처리 규칙

- `RuntimeException` 계열 → 자동 rollback
- `CheckedException` (IOException 등) → 기본적으로 commit (rollback 안 함)
- MyBatis에서 발생하는 `SQLException`은 `DataAccessException`(RuntimeException)으로 변환되어 전파

```java
@Transactional(
    rollbackFor = IOException.class,    // CheckedException도 rollback 대상 지정
    noRollbackFor = MyException.class,  // 이 RuntimeException은 commit
    timeout = 30,                       // 30초 초과 시 rollback
    readOnly = true                     // 읽기 전용 (쓰기 방지 + 성능 최적화)
)
```

### 테스트에서의 `@Transactional`

```java
@MybatisTest  // 내부적으로 @Transactional 포함
// → 테스트 메서드가 끝나면 항상 rollback → DB 상태 원복
```

`@MybatisTest`는 DAO 레이어만 테스트하기 위한 슬라이스 테스트.  
`@SpringBootTest`는 전체 컨텍스트 로드 → `@Transactional` 직접 붙이거나, `@BeforeEach` / `@AfterEach`로 데이터 정리.

---

## 3. 전파 속성 (Propagation)

**상황:** 이미 트랜잭션(TX-A)이 실행 중인데, `@Transactional`이 붙은 다른 메서드(TX-B)를 호출할 때 B를 어떻게 처리할지 결정.

이 프로젝트의 실제 코드:

```java
// TxStartService.java
@Transactional                          // TX-A
public void start(Propagation prop, int mod, int mno) {
    mDao.delete(mno);                   // TX-A 안에서 삭제
    try {
        switch (prop) {
            case REQUIRED     -> sService.required(mod);     // TX-B 호출
            case REQUIRES_NEW -> sService.requiresNew(mod);
            case NESTED       -> sService.nested(mod);
        }
    } catch (RuntimeException e) {
        log.debug("exception: {}", e.getMessage());
    }
}
```

```java
// BasicSimpleService.java
@Transactional(propagation = Propagation.REQUIRED)
public void required(int mod) {
    int i = 1 / mod;   // mod=0이면 ArithmeticException 발생
}

@Transactional(propagation = Propagation.REQUIRES_NEW)
public void requiresNew(int mod) { int i = 1 / mod; }

@Transactional(propagation = Propagation.NESTED)
public void nested(int mod) { int i = 1 / mod; }
```

---

### `REQUIRED` (기본값)

기존 트랜잭션에 합류. 없으면 새로 생성.

```
TX-A 시작
  ├─ mDao.delete(mno) 실행         ← TX-A 참여
  └─ sService.required(0) 호출     ← TX-A에 합류 (새 TX 생성 안 함)
       └─ 1/0 예외 → TX-A 전체에 rollback 마크
TX-A catch로 예외 잡음
TX-A 종료 시점에 rollback 마크 감지 → UnexpectedRollbackException 발생
→ delete()도 rollback
```

**테스트 결과 (`propagationTest1`):** 삭제 실패, 회원이 살아있음.

B에서 예외가 나면 A 전체가 rollback. 하나의 업무로 완전히 묶임.

---

### `REQUIRES_NEW`

기존 트랜잭션과 무관하게 새 트랜잭션 생성. 기존 TX는 일시 중단.

```
TX-A 시작
  ├─ mDao.delete(mno) 실행         ← TX-A 참여
  └─ sService.requiresNew(0) 호출  ← TX-A 중단, TX-B 별도 시작
       └─ 1/0 예외 → TX-B만 rollback
TX-A 재개 → TX-A는 영향 없음 → delete() commit
```

**테스트 결과 (`propagationTest2`):** 삭제 성공, 회원 없음.

B의 실패가 A에 전혀 영향을 주지 않음. 독립적으로 처리해야 하는 작업(로그 저장 등)에 사용.

---

### `NESTED`

기존 트랜잭션 안에 savepoint를 만들어 중첩 실행.

```
TX-A 시작
  ├─ mDao.delete(mno) 실행         ← TX-A 참여
  └─ sService.nested(0) 호출       ← TX-A 내 savepoint 생성
       └─ 1/0 예외 → savepoint까지만 rollback
TX-A는 계속 진행 → delete() commit
```

**테스트 결과 (`propagationTest3`):** 삭제 성공, 회원 없음.

B가 rollback되어도 A는 savepoint 이전으로만 돌아감. 부모 TX가 rollback되면 B도 같이 rollback (REQUIRES_NEW와의 차이).

---

### 전파 속성 정리

| 속성 | 기존 TX 있을 때 | B 실패 시 |
|------|----------------|-----------|
| `REQUIRED` | A에 합류 | A 전체 rollback |
| `REQUIRES_NEW` | A 중단, B 별도 생성 | B만 rollback, A 무관 |
| `NESTED` | A 안에 savepoint | savepoint까지만 rollback |
| `SUPPORTS` | A에 합류 | TX 없어도 실행 |
| `MANDATORY` | A에 합류 | TX 없으면 예외 |
| `NEVER` | 예외 발생 | TX 있으면 안 됨 |
| `NOT_SUPPORTED` | A 중단, TX 없이 실행 | TX 없이 실행 |

---

## 4. 독립성 수준 (Isolation)

동시에 실행 중인 여러 트랜잭션이 서로 데이터를 얼마나 공유하는지 결정. 격리 수준이 낮을수록 성능이 좋고, 높을수록 데이터 일관성이 보장되지만 느려짐.

| 수준 | Dirty Read | Non-Repeatable Read | Phantom Read |
|------|-----------|---------------------|--------------|
| `READ_UNCOMMITTED` | 발생 | 발생 | 발생 |
| `READ_COMMITTED` | 방지 | 발생 | 발생 |
| `REPEATABLE_READ` | 방지 | 방지 | 발생 |
| `SERIALIZABLE` | 방지 | 방지 | 방지 |

- **Dirty Read:** 다른 TX가 아직 commit하지 않은 데이터를 읽음
- **Non-Repeatable Read:** 같은 쿼리를 두 번 실행했을 때 결과가 다름 (중간에 다른 TX가 수정/commit)
- **Phantom Read:** 같은 조건으로 조회했을 때 행 수가 달라짐 (중간에 다른 TX가 insert/delete/commit)

```java
@Transactional(isolation = Isolation.READ_COMMITTED)
public void someMethod() { ... }
```

`DEFAULT`는 DB 설정을 따름. 실무에서는 DBA 영역이며 개발자가 임의로 변경하지 않는 것이 원칙.

---

## 5. Spring AOP 한계

### Bean에 대해서만 동작

Spring AOP는 Spring이 관리하는 Bean에만 적용됨. `new MyService()`로 직접 생성한 객체에는 Proxy가 없으므로 `@Transactional` 무의미.

### 같은 클래스 내부 호출 문제

```java
@Service
public class MyService {

    @Transactional
    public void methodA() {
        methodB();  // this.methodB() 호출 → Proxy를 거치지 않음
    }

    @Transactional  // 이 선언이 무시됨
    public void methodB() {
        // 실제로는 TX 없이 실행됨
    }
}
```

**이유:** 외부에서 `methodA()`를 호출할 때는 Proxy를 거치지만, `methodA()` 내부에서 `methodB()`를 호출할 때는 `this` 참조로 직접 호출 → Proxy 우회 → `@Transactional` 적용 안 됨.

```
외부 → [Proxy] → methodA() 실행  ← TX 적용됨
                    └─ this.methodB() 직접 호출  ← Proxy 없음, TX 없음
```

**해결:** `methodB()`를 별도 Bean으로 분리.

```java
@Service
public class MyServiceB {
    @Transactional
    public void methodB() { ... }  // 외부에서 호출되므로 Proxy 동작
}

@Service
public class MyServiceA {
    private final MyServiceB serviceB;

    public void methodA() {
        serviceB.methodB();  // Proxy를 통해 호출 → TX 적용됨
    }
}
```
