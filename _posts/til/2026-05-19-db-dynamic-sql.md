---
layout: post
title: "동적 SQL"
date: 2026-05-19 00:00:00 +0900
permalink: /blog/db-dynamic-sql/
tags: ["db", "backend"]
source_path: "db/dynamic-sql.md"
last_modified_at: 2026-05-19
math: true
---

---

## 1. `#{}` vs `${}`

| 구분 | `#{}` | `${}` |
|------|-------|-------|
| 처리 방식 | PreparedStatement (값 바인딩) | Statement (문자열 직접 치환) |
| 대체 가능 범위 | 값(value)만 | 테이블명, 컬럼명까지 |
| SQL 인젝션 | 안전 | 취약 |

```xml
<!-- #{}: 값 자리에 ?를 놓고 나중에 바인딩 -->
<select id="select" resultType="Member">
    select * from member where email = #{email}
</select>
<!-- 실행: WHERE email = ? → JDBC가 값을 안전하게 바인딩 -->

<!-- ${}: 문자열 그대로 이어붙임 -->
select * from member order by ${columnName}
<!-- 실행: ORDER BY name → 문자열이 쿼리에 그대로 박힘 -->
```

**결론:** 값은 무조건 `#{}`. `${}`는 테이블명이나 컬럼명처럼 바인딩이 불가능한 경우에만, 입력값 검증 후 사용.

---

## 2. 동적 SQL 태그

### `<if>`

조건에 따라 SQL 조각을 포함하거나 제외:

```xml
<!-- member.xml -->
<sql id="searchCondition">
    <where>
        <if test="key=='name' and word != null">
            name like concat('%', #{word}, '%')
        </if>
        <if test="key=='email' and word != null">
            email like concat('%', #{word}, '%')
        </if>
    </where>
</sql>
```

`test` 속성에 Java 표현식을 쓰며, 객체의 필드명을 그대로 참조. `and`, `or`, `==`, `!=` 사용 가능.

---

### `<where>`

`WHERE` 키워드를 자동으로 관리:

- 내부 조건이 하나라도 있으면 `WHERE` 추가
- 조건이 전혀 없으면 `WHERE` 생략
- 첫 조건 앞의 `AND` / `OR` 자동 제거

```xml
<where>
    <if test="key=='name' and word != null">
        name like concat('%', #{word}, '%')
    </if>
    <if test="key=='email' and word != null">
        AND email like concat('%', #{word}, '%')
    </if>
</where>
<!-- 첫 번째 조건만 만족할 경우: WHERE name like '%kim%' -->
<!-- 두 조건 모두 없을 경우: WHERE 자체가 붙지 않음 -->
```

---

### `<set>`

UPDATE의 `SET` 절을 동적으로 구성. 마지막 쉼표를 자동 제거:

```xml
<update id="update">
    update member
    <set>
        <if test="name != null">name = #{name},</if>
        <if test="password != null">password = #{password},</if>
        <if test="role != null">role = #{role},</if>
    </set>
    where email = #{email}
</update>
```

---

### `<choose>` / `<when>` / `<otherwise>`

Java의 switch-case와 동일. 여러 조건 중 하나만 선택:

```xml
<choose>
    <when test="key == 'name'">
        name like concat('%', #{word}, '%')
    </when>
    <when test="key == 'email'">
        email like concat('%', #{word}, '%')
    </when>
    <otherwise>
        1=1
    </otherwise>
</choose>
```

`<if>` 여러 개는 조건을 독립적으로 평가하지만, `<choose>`는 처음 맞는 것 하나만 실행.

---

### `<foreach>`

컬렉션을 순회하며 IN 절 등을 생성:

```xml
<delete id="deleteAll">
    delete from member
    where mno in
    <foreach collection="list" item="mno" open="(" separator="," close=")">
        #{mno}
    </foreach>
</delete>
<!-- 결과: DELETE FROM member WHERE mno IN (1, 2, 3) -->
```

| 속성 | 의미 |
|------|------|
| `collection` | 파라미터 이름 (`list`, `array`, 또는 Map key) |
| `item` | 각 원소를 참조할 변수명 |
| `open` / `close` | 전체를 감싸는 문자 |
| `separator` | 원소 사이 구분자 |

---

### `<trim>`

`<where>`나 `<set>`을 직접 커스터마이징할 때 사용. 앞뒤 특정 문자열을 추가하거나 제거:

```xml
<trim prefix="WHERE" prefixOverrides="AND |OR ">
    <if test="name != null">AND name = #{name}</if>
    <if test="email != null">AND email = #{email}</if>
</trim>
<!-- <where>와 동일한 동작: 앞의 AND/OR 제거하고 WHERE 붙임 -->
```

`<where>` = `prefix="WHERE" prefixOverrides="AND |OR "` 의 shortcut.  
`<set>` = `prefix="SET" suffixOverrides=","` 의 shortcut.

---

### `CDATA`

XML에서 `<`, `>`, `&`는 예약 문자라 태그로 오해. `CDATA`로 감싸면 순수 텍스트로 처리:

```xml
<!-- 오류 발생 -->
<if test="age != null">age &lt; #{age}</if>

<!-- CDATA 사용 -->
<if test="age != null">
    <![CDATA[ age < #{age} ]]>
</if>
```

---

### `<sql>` / `<include>`

반복되는 SQL 조각을 한 곳에 정의하고 여러 쿼리에서 재사용:

```xml
<!-- member.xml: 한 번 정의 -->
<sql id="searchCondition">
    <where>
        <if test="key=='name' and word != null">
            name like concat('%', #{word}, '%')
        </if>
        <if test="key=='email' and word != null">
            email like concat('%', #{word}, '%')
        </if>
    </where>
</sql>

<!-- 여러 쿼리에서 가져다 씀 -->
<select id="getTotalCount">
    select count(mno) from member
    <include refid="searchCondition"/>
</select>

<select id="search">
    select * from member
    <include refid="searchCondition"/>
    order by mno desc limit #{offset}, #{itemsPerPage}
</select>
```

