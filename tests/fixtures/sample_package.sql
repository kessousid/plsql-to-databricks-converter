CREATE OR REPLACE PACKAGE emp_pkg IS
    PROCEDURE hire_employee(p_name VARCHAR2, p_salary NUMBER);
    FUNCTION get_count RETURN NUMBER;
END emp_pkg;
/

CREATE OR REPLACE PACKAGE BODY emp_pkg IS

    g_hire_count NUMBER := 0;

    PROCEDURE hire_employee(p_name VARCHAR2, p_salary NUMBER) IS
    BEGIN
        INSERT INTO employees (employee_name, salary, hire_date)
        VALUES (p_name, p_salary, SYSDATE);

        g_hire_count := g_hire_count + 1;
        DBMS_OUTPUT.PUT_LINE('Hired: ' || p_name);
        COMMIT;
    END hire_employee;

    FUNCTION get_count RETURN NUMBER IS
    BEGIN
        RETURN g_hire_count;
    END get_count;

END emp_pkg;
/
